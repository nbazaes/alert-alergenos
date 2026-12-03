package cl.allerscan.offline.data

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import cl.allerscan.offline.pipeline.AllergenSeverity
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

private val Context.profileDataStore: DataStore<Preferences> by preferencesDataStore(name = "allerscan_profile")

data class LocalUserProfile(
    val alias: String = "Usuario local",
    val strictTraces: Boolean = false,
    val selectedAllergens: Map<String, AllergenSeverity> = emptyMap(),
)

/**
 * Almacenamiento local del perfil de usuario (sin cuentas remotas ni servidor).
 */
class UserProfileStore(private val context: Context) {

    private val json = Json { ignoreUnknownKeys = true }

    val profileFlow: Flow<LocalUserProfile> = context.profileDataStore.data.map { prefs ->
        val alias = prefs[KEY_ALIAS]?.ifBlank { "Usuario local" } ?: "Usuario local"
        val strictTraces = prefs[KEY_STRICT_TRACES] ?: false
        val rawMap = prefs[KEY_ALLERGENS_JSON] ?: "{}"
        val parsed = runCatching {
            json.decodeFromString<Map<String, AllergenSeverity>>(rawMap)
        }.getOrDefault(emptyMap())
        LocalUserProfile(
            alias = alias,
            strictTraces = strictTraces,
            selectedAllergens = parsed,
        )
    }

    suspend fun updateAlias(alias: String) {
        context.profileDataStore.edit { prefs ->
            prefs[KEY_ALIAS] = alias.trim().ifBlank { "Usuario local" }
        }
    }

    suspend fun updateStrictTraces(enabled: Boolean) {
        context.profileDataStore.edit { prefs ->
            prefs[KEY_STRICT_TRACES] = enabled
        }
    }

    suspend fun setAllergen(code: String, severity: AllergenSeverity?) {
        context.profileDataStore.edit { prefs ->
            val current = runCatching {
                json.decodeFromString<Map<String, AllergenSeverity>>(prefs[KEY_ALLERGENS_JSON] ?: "{}")
            }.getOrDefault(emptyMap()).toMutableMap()

            if (severity == null) {
                current.remove(code)
            } else {
                current[code] = severity
            }
            prefs[KEY_ALLERGENS_JSON] = json.encodeToString(current)
        }
    }

    companion object {
        private val KEY_ALIAS = stringPreferencesKey("alias")
        private val KEY_STRICT_TRACES = booleanPreferencesKey("strict_traces")
        private val KEY_ALLERGENS_JSON = stringPreferencesKey("allergens_json")
    }
}
