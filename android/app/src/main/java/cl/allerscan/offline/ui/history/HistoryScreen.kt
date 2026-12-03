package cl.allerscan.offline.ui.history

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import cl.allerscan.offline.data.ScanRecord
import cl.allerscan.offline.pipeline.Verdict
import cl.allerscan.offline.ui.components.ScanResultCard
import cl.allerscan.offline.ui.components.verdictVisuals
import cl.allerscan.offline.ui.theme.RefractColors
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun HistoryScreen(
    scans: List<ScanRecord>,
    onDeleteScan: (Long) -> Unit,
    onClearAll: () -> Unit,
) {
    var selectedFilter by remember { mutableStateOf<Verdict?>(null) }
    var expandedId by remember { mutableStateOf<Long?>(null) }

    val filtered = remember(scans, selectedFilter) {
        if (selectedFilter == null) scans else scans.filter { it.output.verdict == selectedFilter }
    }
    val formatter = remember { SimpleDateFormat("dd MMM · HH:mm", Locale("es", "CL")) }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Spacer(Modifier.height(10.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = "Historial local",
                        style = MaterialTheme.typography.headlineMedium,
                    )
                    Text(
                        text = "${scans.size} escaneo(s) guardado(s) en SQLite",
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                if (scans.isNotEmpty()) {
                    TextButton(onClick = onClearAll) {
                        Text("Limpiar todo", color = RefractColors.Danger)
                    }
                }
            }
        }

        item {
            val filters: List<Pair<Verdict?, String>> = listOf(
                null to "Todos",
                Verdict.APTO to "Apto",
                Verdict.PRECAUCION_TRAZAS to "Trazas",
                Verdict.NO_APTO to "No apto",
                Verdict.BLOQUEADO to "Bloqueado",
            )
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(filters) { (verdict, label) ->
                    val selected = selectedFilter == verdict
                    FilterChip(
                        selected = selected,
                        onClick = { selectedFilter = verdict },
                        label = { Text(label) },
                        colors = FilterChipDefaults.filterChipColors(
                            selectedContainerColor = RefractColors.AccentSoft,
                            selectedLabelColor = RefractColors.AccentHi,
                        ),
                    )
                }
            }
        }

        if (filtered.isEmpty()) {
            item {
                Surface(
                    color = RefractColors.Paper2,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(1.dp, RefractColors.Rule),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(
                        text = "Aún no hay escaneos registrados para este filtro.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = RefractColors.Muted,
                        modifier = Modifier.padding(20.dp),
                    )
                }
            }
        } else {
            items(filtered, key = { it.id }) { record ->
                val visuals = verdictVisuals(record.output.verdict)
                val isExpanded = expandedId == record.id

                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Card(
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = RefractColors.Light),
                        border = BorderStroke(1.dp, visuals.border),
                        modifier = Modifier
                            .fillMaxWidth()
                            .clickable { expandedId = if (isExpanded) null else record.id },
                    ) {
                        Row(
                            modifier = Modifier.padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                ) {
                                    Surface(
                                        color = visuals.accent,
                                        shape = RoundedCornerShape(999.dp),
                                    ) {
                                        Text(
                                            text = visuals.title,
                                            style = MaterialTheme.typography.labelMedium,
                                            color = Color.White,
                                            modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp),
                                        )
                                    }
                                    Text(
                                        text = formatter.format(Date(record.createdAtEpochMs)),
                                        style = MaterialTheme.typography.bodySmall,
                                    )
                                }
                                Spacer(Modifier.height(6.dp))
                                Text(
                                    text = record.output.summaryEs,
                                    style = MaterialTheme.typography.bodyMedium,
                                    maxLines = if (isExpanded) 10 else 2,
                                )
                            }
                            IconButton(onClick = { onDeleteScan(record.id) }) {
                                Icon(
                                    imageVector = Icons.Outlined.DeleteOutline,
                                    contentDescription = "Eliminar",
                                    tint = RefractColors.Muted,
                                    modifier = Modifier.size(20.dp),
                                )
                            }
                        }
                    }

                    if (isExpanded) {
                        ScanResultCard(output = record.output)
                    }
                }
            }
        }

        item { Spacer(Modifier.height(20.dp)) }
    }
}
