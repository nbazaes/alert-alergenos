package cl.allerscan.offline.ui.metrics

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import cl.allerscan.offline.data.LocalMetricsSummary
import cl.allerscan.offline.ui.theme.RefractColors

@Composable
fun MetricsScreen(
    metrics: LocalMetricsSummary,
    taxonomyVersion: String,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text(
            text = "Métricas on-device",
            style = MaterialTheme.typography.headlineMedium,
        )
        Text(
            text = "Telemetría calculada localmente sobre tu historial en SQLite (sin envíos externos).",
            style = MaterialTheme.typography.bodyMedium,
            color = RefractColors.Muted,
        )

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            KpiCard(
                title = "Escaneos",
                value = metrics.totalScans.toString(),
                subtitle = "Total en dispositivo",
                accent = RefractColors.Accent,
                modifier = Modifier.weight(1f),
            )
            KpiCard(
                title = "Latencia media",
                value = "${metrics.avgLatencyMs} ms",
                subtitle = "P95: ${metrics.p95LatencyMs} ms",
                accent = RefractColors.Ink,
                modifier = Modifier.weight(1f),
            )
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            KpiCard(
                title = "Bloqueo guardrail",
                value = "${"%.1f".format(metrics.blockRatePct)}%",
                subtitle = "${metrics.blockedCount} foto(s) bloqueada(s)",
                accent = RefractColors.Caution,
                modifier = Modifier.weight(1f),
            )
            KpiCard(
                title = "Precisión feedback",
                value = metrics.positiveFeedbackPct?.let { "${"%.0f".format(it)}%" } ?: "—",
                subtitle = "${metrics.totalFeedback} evaluación(es)",
                accent = RefractColors.Safe,
                modifier = Modifier.weight(1f),
            )
        }

        Card(
            shape = RoundedCornerShape(22.dp),
            colors = CardDefaults.cardColors(containerColor = RefractColors.Light),
            border = BorderStroke(1.dp, RefractColors.Rule),
            modifier = Modifier.fillMaxWidth(),
        ) {
            Column(
                modifier = Modifier.padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Text(
                    text = "Distribución de veredictos",
                    style = MaterialTheme.typography.titleMedium,
                )
                VerdictCounterRow("Apto para el perfil", metrics.aptoCount, RefractColors.Safe)
                VerdictCounterRow("Precaución por trazas", metrics.cautionCount, RefractColors.Caution)
                VerdictCounterRow("No apto", metrics.noAptoCount, RefractColors.Danger)
                VerdictCounterRow("Bloqueado por guardrail", metrics.blockedCount, RefractColors.Ink2)
            }
        }

        Surface(
            color = RefractColors.Paper2,
            shape = RoundedCornerShape(16.dp),
            border = BorderStroke(1.dp, RefractColors.Rule),
            modifier = Modifier.fillMaxWidth(),
        ) {
            Column(
                modifier = Modifier.padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                Text(
                    text = "Motor embebido en esta app",
                    style = MaterialTheme.typography.titleMedium,
                )
                Text(
                    text = "• OCR: Google ML Kit Text Recognition v2 (bundled offline)",
                    style = MaterialTheme.typography.bodySmall,
                )
                Text(
                    text = "• Clasificador NLP: BETO ONNX INT8 (28 clases, 14 alérgenos + trazas)",
                    style = MaterialTheme.typography.bodySmall,
                )
                Text(
                    text = "• Taxonomía determinista: MINSAL v$taxonomyVersion (14 alérgenos)",
                    style = MaterialTheme.typography.bodySmall,
                )
                Text(
                    text = "• Permisos de red: ninguno (sin INTERNET en AndroidManifest)",
                    style = MaterialTheme.typography.bodySmall,
                    color = RefractColors.Safe,
                )
            }
        }

        Spacer(Modifier.height(16.dp))
    }
}

@Composable
private fun KpiCard(
    title: String,
    value: String,
    subtitle: String,
    accent: Color,
    modifier: Modifier = Modifier,
) {
    Card(
        modifier = modifier,
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = RefractColors.Light),
        border = BorderStroke(1.dp, RefractColors.Rule),
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Text(text = title, style = MaterialTheme.typography.bodySmall, color = RefractColors.Muted)
            Text(
                text = value,
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.SemiBold,
                color = accent,
            )
            Text(text = subtitle, style = MaterialTheme.typography.bodySmall, color = RefractColors.Ink2)
        }
    }
}

@Composable
private fun VerdictCounterRow(label: String, count: Int, accent: Color) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(text = label, style = MaterialTheme.typography.bodyMedium, color = RefractColors.Ink2)
        Text(
            text = count.toString(),
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.SemiBold,
            color = accent,
        )
    }
}
