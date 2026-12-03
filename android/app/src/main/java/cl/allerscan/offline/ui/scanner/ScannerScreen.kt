package cl.allerscan.offline.ui.scanner

import android.Manifest
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Matrix
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.Camera
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.CameraAlt
import androidx.compose.material.icons.outlined.FlashOff
import androidx.compose.material.icons.outlined.FlashOn
import androidx.compose.material.icons.outlined.PhotoLibrary
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import cl.allerscan.offline.data.LocalUserProfile
import cl.allerscan.offline.ui.components.ScanResultCard
import cl.allerscan.offline.ui.theme.RefractColors

@Composable
fun ScannerScreen(
    viewModel: ScannerViewModel,
    profile: LocalUserProfile,
    onNavigateToProfile: () -> Unit,
) {
    val context = LocalContext.current
    val uiState by viewModel.uiState.collectAsState()
    val scrollState = rememberScrollState()

    var hasCameraPermission by remember {
        mutableStateOf(
            ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) ==
                PackageManager.PERMISSION_GRANTED,
        )
    }

    val permissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission(),
    ) { granted ->
        hasCameraPermission = granted
    }

    val photoPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia(),
    ) { uri ->
        if (uri != null) {
            viewModel.analyzeUri(uri)
        }
    }

    // Auto-scroll hacia el resultado cuando termina el análisis
    LaunchedEffect(uiState.lastRecord?.id) {
        if (uiState.lastRecord != null) {
            scrollState.animateScrollTo(scrollState.maxValue)
        }
    }

    if (uiState.isAnalyzing) {
        AnalysisFullScreenModal(stageMessage = uiState.stageMessage)
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(scrollState)
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        // Banner resumen del perfil activo
        Surface(
            color = RefractColors.Light,
            shape = RoundedCornerShape(16.dp),
            border = BorderStroke(1.dp, RefractColors.Rule),
            modifier = Modifier.fillMaxWidth(),
        ) {
            Row(
                modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = "Perfil activo: ${profile.alias}",
                        style = MaterialTheme.typography.titleMedium,
                        color = RefractColors.Ink,
                    )
                    val count = profile.selectedAllergens.size
                    Text(
                        text = if (count == 0) {
                            "Sin alérgenos configurados todavía"
                        } else {
                            "$count alérgeno(s) activo(s)" + if (profile.strictTraces) " · Estricto en trazas" else ""
                        },
                        style = MaterialTheme.typography.bodySmall,
                        color = RefractColors.Muted,
                    )
                }
                OutlinedButton(
                    onClick = onNavigateToProfile,
                    shape = RoundedCornerShape(999.dp),
                    border = BorderStroke(1.dp, RefractColors.Rule),
                ) {
                    Text("Editar", color = RefractColors.Accent)
                }
            }
        }

        // Visor de cámara CameraX o solicitud de permiso
        if (hasCameraPermission) {
            CameraCapturePanel(
                isBusy = uiState.isAnalyzing,
                onCaptured = { bitmap -> viewModel.analyzeBitmap(bitmap) },
                onPickGallery = {
                    photoPickerLauncher.launch(
                        PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly),
                    )
                },
            )
        } else {
            Surface(
                color = RefractColors.Paper2,
                shape = RoundedCornerShape(22.dp),
                border = BorderStroke(1.dp, RefractColors.Rule),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(
                    modifier = Modifier.padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    Icon(
                        imageVector = Icons.Outlined.CameraAlt,
                        contentDescription = null,
                        tint = RefractColors.Accent,
                        modifier = Modifier.size(40.dp),
                    )
                    Text(
                        text = "Activa la cámara para escanear ingredientes en tiempo real",
                        style = MaterialTheme.typography.titleMedium,
                        textAlign = TextAlign.Center,
                    )
                    Text(
                        text = "Las fotos se procesan 100% en tu teléfono y nunca salen del dispositivo.",
                        style = MaterialTheme.typography.bodySmall,
                        textAlign = TextAlign.Center,
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Button(
                            onClick = { permissionLauncher.launch(Manifest.permission.CAMERA) },
                            shape = RoundedCornerShape(999.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = RefractColors.Accent),
                        ) {
                            Text("Permitir cámara")
                        }
                        OutlinedButton(
                            onClick = {
                                photoPickerLauncher.launch(
                                    PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly),
                                )
                            },
                            shape = RoundedCornerShape(999.dp),
                        ) {
                            Icon(Icons.Outlined.PhotoLibrary, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Galería")
                        }
                    }
                }
            }
        }

        // Mensaje de error si hubo excepción inesperada
        uiState.errorMessage?.let { err ->
            Surface(
                color = RefractColors.DangerSoft,
                shape = RoundedCornerShape(14.dp),
                border = BorderStroke(1.dp, RefractColors.DangerBorder),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text(
                    text = err,
                    style = MaterialTheme.typography.bodyMedium,
                    color = RefractColors.Danger,
                    modifier = Modifier.padding(14.dp),
                )
            }
        }

        // Resultado del último escaneo
        uiState.lastRecord?.let { record ->
            ScanResultCard(
                output = record.output,
                feedbackSubmitted = uiState.feedbackSubmitted,
                onFeedback = { isAccurate -> viewModel.submitFeedback(isAccurate) },
            )
        }

        Spacer(Modifier.height(16.dp))
    }
}

@Composable
private fun CameraCapturePanel(
    isBusy: Boolean,
    onCaptured: (Bitmap) -> Unit,
    onPickGallery: () -> Unit,
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val previewView = remember { PreviewView(context) }
    val imageCapture = remember {
        ImageCapture.Builder()
            .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
            .build()
    }
    var camera by remember { mutableStateOf<Camera?>(null) }
    var torchEnabled by remember { mutableStateOf(false) }

    DisposableEffect(lifecycleOwner) {
        val cameraProviderFuture = ProcessCameraProvider.getInstance(context)
        val executor = ContextCompat.getMainExecutor(context)
        cameraProviderFuture.addListener(
            {
                runCatching {
                    val provider = cameraProviderFuture.get()
                    val preview = Preview.Builder().build().also {
                        it.surfaceProvider = previewView.surfaceProvider
                    }
                    provider.unbindAll()
                    camera = provider.bindToLifecycle(
                        lifecycleOwner,
                        CameraSelector.DEFAULT_BACK_CAMERA,
                        preview,
                        imageCapture,
                    )
                }
            },
            executor,
        )
        onDispose {
            runCatching { cameraProviderFuture.get().unbindAll() }
        }
    }

    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(340.dp)
                .clip(RoundedCornerShape(22.dp))
                .background(Color.Black),
        ) {
            AndroidView(
                factory = { previewView },
                modifier = Modifier.fillMaxSize(),
            )

            // Guía de encuadre para el bloque de ingredientes
            Box(
                modifier = Modifier
                    .align(Alignment.Center)
                    .fillMaxWidth(0.86f)
                    .height(170.dp)
                    .border(
                        width = 2.dp,
                        color = Color.White.copy(alpha = 0.85f),
                        shape = RoundedCornerShape(16.dp),
                    ),
            )

            Surface(
                color = Color.Black.copy(alpha = 0.55f),
                shape = RoundedCornerShape(999.dp),
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .padding(top = 12.dp),
            ) {
                Text(
                    text = "Enfoca la lista de ingredientes sin reflejos",
                    style = MaterialTheme.typography.labelMedium,
                    color = Color.White,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                )
            }

            IconButton(
                onClick = {
                    val next = !torchEnabled
                    torchEnabled = next
                    camera?.cameraControl?.enableTorch(next)
                },
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(10.dp)
                    .background(Color.Black.copy(alpha = 0.5f), CircleShape),
            ) {
                Icon(
                    imageVector = if (torchEnabled) Icons.Outlined.FlashOn else Icons.Outlined.FlashOff,
                    contentDescription = "Linterna",
                    tint = Color.White,
                )
            }
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Button(
                onClick = {
                    val executor = ContextCompat.getMainExecutor(context)
                    imageCapture.takePicture(
                        executor,
                        object : ImageCapture.OnImageCapturedCallback() {
                            override fun onCaptureSuccess(image: ImageProxy) {
                                val bmp = image.toRotatedBitmap()
                                image.close()
                                if (bmp != null) onCaptured(bmp)
                            }

                            override fun onError(exception: ImageCaptureException) {
                                // Ignorado silenciosamente; el usuario puede reintentar
                            }
                        },
                    )
                },
                enabled = !isBusy,
                shape = RoundedCornerShape(999.dp),
                colors = ButtonDefaults.buttonColors(containerColor = RefractColors.Accent),
                modifier = Modifier
                    .weight(1f)
                    .height(50.dp),
            ) {
                Icon(Icons.Outlined.CameraAlt, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text("Escanear etiqueta")
            }

            OutlinedButton(
                onClick = onPickGallery,
                enabled = !isBusy,
                shape = RoundedCornerShape(999.dp),
                border = BorderStroke(1.dp, RefractColors.Rule),
                modifier = Modifier.height(50.dp),
            ) {
                Icon(Icons.Outlined.PhotoLibrary, contentDescription = null, tint = RefractColors.Ink)
                Spacer(Modifier.width(6.dp))
                Text("Galería", color = RefractColors.Ink)
            }
        }
    }
}

@Composable
private fun AnalysisFullScreenModal(stageMessage: String) {
    Dialog(
        onDismissRequest = {},
        properties = DialogProperties(
            dismissOnBackPress = false,
            dismissOnClickOutside = false,
            usePlatformDefaultWidth = false,
        ),
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(RefractColors.Paper.copy(alpha = 0.96f)),
            contentAlignment = Alignment.Center,
        ) {
            Column(
                modifier = Modifier.padding(32.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                CircularProgressIndicator(
                    color = RefractColors.Accent,
                    strokeWidth = 3.dp,
                    modifier = Modifier.size(48.dp),
                )
                Text(
                    text = "Analizando envase en tu dispositivo",
                    style = MaterialTheme.typography.titleLarge,
                    textAlign = TextAlign.Center,
                )
                Text(
                    text = stageMessage.ifBlank { "Ejecutando pipeline offline..." },
                    style = MaterialTheme.typography.bodyMedium,
                    color = RefractColors.Muted,
                    textAlign = TextAlign.Center,
                )
            }
        }
    }
}

private fun ImageProxy.toRotatedBitmap(): Bitmap? {
    val raw = runCatching { toBitmap() }.getOrNull() ?: return null
    val degrees = imageInfo.rotationDegrees.toFloat()
    if (degrees == 0f) return raw
    val matrix = Matrix().apply { postRotate(degrees) }
    val rotated = Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, matrix, true)
    if (rotated !== raw) raw.recycle()
    return rotated
}
