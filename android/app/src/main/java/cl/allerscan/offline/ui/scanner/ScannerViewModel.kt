package cl.allerscan.offline.ui.scanner

import android.graphics.Bitmap
import android.net.Uri
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import cl.allerscan.offline.data.AllerScanRepository
import cl.allerscan.offline.data.ScanRecord
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class ScannerUiState(
    val isAnalyzing: Boolean = false,
    val stageMessage: String = "",
    val lastRecord: ScanRecord? = null,
    val feedbackSubmitted: Boolean? = null,
    val errorMessage: String? = null,
)

class ScannerViewModel(
    private val repository: AllerScanRepository,
) : ViewModel() {

    private val _uiState = MutableStateFlow(ScannerUiState())
    val uiState: StateFlow<ScannerUiState> = _uiState.asStateFlow()

    fun analyzeUri(uri: Uri) {
        if (_uiState.value.isAnalyzing) return
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    isAnalyzing = true,
                    stageMessage = "Preparando imagen...",
                    errorMessage = null,
                    feedbackSubmitted = null,
                )
            }
            runCatching {
                repository.scanFromUri(uri) { stage ->
                    _uiState.update { it.copy(stageMessage = stage) }
                }
            }.onSuccess { record ->
                _uiState.update {
                    it.copy(
                        isAnalyzing = false,
                        stageMessage = "",
                        lastRecord = record,
                    )
                }
            }.onFailure { err ->
                _uiState.update {
                    it.copy(
                        isAnalyzing = false,
                        stageMessage = "",
                        errorMessage = err.message ?: "Error al analizar la imagen.",
                    )
                }
            }
        }
    }

    fun analyzeBitmap(bitmap: Bitmap) {
        if (_uiState.value.isAnalyzing) return
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    isAnalyzing = true,
                    stageMessage = "Preparando captura...",
                    errorMessage = null,
                    feedbackSubmitted = null,
                )
            }
            runCatching {
                repository.scanFromBitmap(bitmap) { stage ->
                    _uiState.update { it.copy(stageMessage = stage) }
                }
            }.onSuccess { record ->
                _uiState.update {
                    it.copy(
                        isAnalyzing = false,
                        stageMessage = "",
                        lastRecord = record,
                    )
                }
            }.onFailure { err ->
                _uiState.update {
                    it.copy(
                        isAnalyzing = false,
                        stageMessage = "",
                        errorMessage = err.message ?: "Error al analizar la captura.",
                    )
                }
            }
        }
    }

    fun submitFeedback(isAccurate: Boolean) {
        val scanId = _uiState.value.lastRecord?.id ?: return
        viewModelScope.launch {
            repository.submitFeedback(scanId = scanId, isAccurate = isAccurate)
            _uiState.update { it.copy(feedbackSubmitted = isAccurate) }
        }
    }

    class Factory(private val repository: AllerScanRepository) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T =
            ScannerViewModel(repository) as T
    }
}
