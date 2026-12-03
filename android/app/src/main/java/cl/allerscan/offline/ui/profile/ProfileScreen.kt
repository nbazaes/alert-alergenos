package cl.allerscan.offline.ui.profile

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import cl.allerscan.offline.data.LocalUserProfile
import cl.allerscan.offline.pipeline.AllergenCatalogItem
import cl.allerscan.offline.pipeline.AllergenSeverity
import cl.allerscan.offline.ui.theme.RefractColors

@Composable
fun ProfileScreen(
    profile: LocalUserProfile,
    catalog: List<AllergenCatalogItem>,
    taxonomyVersion: String,
    onUpdateAlias: (String) -> Unit,
    onToggleStrictTraces: (Boolean) -> Unit,
    onSelectAllergen: (String, AllergenSeverity?) -> Unit,
) {
    var aliasDraft by remember(profile.alias) { mutableStateOf(profile.alias) }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Spacer(Modifier.height(10.dp))
            Text(
                text = "Perfil sanitario local",
                style = MaterialTheme.typography.headlineMedium,
            )
            Spacer(Modifier.height(4.dp))
            Text(
                text = "Tus preferencias viven únicamente en este teléfono (sin cuentas externas ni servidores).",
                style = MaterialTheme.typography.bodyMedium,
                color = RefractColors.Muted,
            )
        }

        // Alias + Modo estricto en trazas
        item {
            Card(
                shape = RoundedCornerShape(22.dp),
                colors = CardDefaults.cardColors(containerColor = RefractColors.Light),
                border = BorderStroke(1.dp, RefractColors.Rule),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp),
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        OutlinedTextField(
                            value = aliasDraft,
                            onValueChange = { aliasDraft = it },
                            label = { Text("Alias local (seudónimo)") },
                            singleLine = true,
                            modifier = Modifier.weight(1f),
                        )
                        OutlinedButton(
                            onClick = { onUpdateAlias(aliasDraft) },
                            shape = RoundedCornerShape(999.dp),
                            border = BorderStroke(1.dp, RefractColors.Accent),
                        ) {
                            Text("Guardar", color = RefractColors.Accent)
                        }
                    }

                    Surface(
                        color = RefractColors.Paper2,
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Row(
                            modifier = Modifier.padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = "Modo estricto en trazas",
                                    style = MaterialTheme.typography.titleMedium,
                                )
                                Text(
                                    text = "Marca como NO APTO cualquier envase con advertencia de trazas de tus alérgenos.",
                                    style = MaterialTheme.typography.bodySmall,
                                )
                            }
                            Switch(
                                checked = profile.strictTraces,
                                onCheckedChange = onToggleStrictTraces,
                                colors = SwitchDefaults.colors(
                                    checkedThumbColor = Color.White,
                                    checkedTrackColor = RefractColors.Danger,
                                ),
                            )
                        }
                    }
                }
            }
        }

        item {
            Text(
                text = "14 alérgenos obligatorios MINSAL (v$taxonomyVersion)",
                style = MaterialTheme.typography.titleLarge,
            )
        }

        items(catalog, key = { it.code }) { item ->
            val currentSeverity = profile.selectedAllergens[item.code]
            AllergenProfileCard(
                item = item,
                selectedSeverity = currentSeverity,
                onSelect = { next -> onSelectAllergen(item.code, next) },
            )
        }

        item {
            Spacer(Modifier.height(20.dp))
        }
    }
}

@Composable
private fun AllergenProfileCard(
    item: AllergenCatalogItem,
    selectedSeverity: AllergenSeverity?,
    onSelect: (AllergenSeverity?) -> Unit,
) {
    val borderColor = when (selectedSeverity) {
        AllergenSeverity.ALERGIA -> RefractColors.DangerBorder
        AllergenSeverity.INTOLERANCIA -> RefractColors.CautionBorder
        null -> RefractColors.Rule
    }

    Card(
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = RefractColors.Light),
        border = BorderStroke(1.dp, borderColor),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(
                text = item.nameEs,
                style = MaterialTheme.typography.titleMedium,
                color = RefractColors.Ink,
            )
            Text(
                text = item.descriptionEs,
                style = MaterialTheme.typography.bodySmall,
                color = RefractColors.Ink2,
            )
            if (item.exampleDerivatives.isNotEmpty()) {
                Text(
                    text = "Derivados ocultos: ${item.exampleDerivatives.joinToString(", ")}",
                    style = MaterialTheme.typography.bodySmall,
                    color = RefractColors.Hidden,
                )
            }
            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                modifier = Modifier.fillMaxWidth(),
            ) {
                // Alergia -> bg-danger (según convención del proyecto)
                val isAlergia = selectedSeverity == AllergenSeverity.ALERGIA
                OutlinedButton(
                    onClick = { onSelect(if (isAlergia) null else AllergenSeverity.ALERGIA) },
                    shape = RoundedCornerShape(999.dp),
                    colors = ButtonDefaults.outlinedButtonColors(
                        containerColor = if (isAlergia) RefractColors.Danger else Color.Transparent,
                        contentColor = if (isAlergia) Color.White else RefractColors.Danger,
                    ),
                    border = BorderStroke(1.dp, RefractColors.DangerBorder),
                    modifier = Modifier.weight(1f),
                ) {
                    Text("Alergia")
                }

                // Intolerancia -> bg-caution (según convención del proyecto)
                val isIntolerancia = selectedSeverity == AllergenSeverity.INTOLERANCIA
                OutlinedButton(
                    onClick = { onSelect(if (isIntolerancia) null else AllergenSeverity.INTOLERANCIA) },
                    shape = RoundedCornerShape(999.dp),
                    colors = ButtonDefaults.outlinedButtonColors(
                        containerColor = if (isIntolerancia) RefractColors.Caution else Color.Transparent,
                        contentColor = if (isIntolerancia) Color.White else RefractColors.Caution,
                    ),
                    border = BorderStroke(1.dp, RefractColors.CautionBorder),
                    modifier = Modifier.weight(1f),
                ) {
                    Text("Intolerancia")
                }
            }
        }
    }
}
