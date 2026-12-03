package cl.allerscan.offline.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Block
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.Dangerous
import androidx.compose.material.icons.outlined.ExpandLess
import androidx.compose.material.icons.outlined.ExpandMore
import androidx.compose.material.icons.outlined.ThumbDown
import androidx.compose.material.icons.outlined.ThumbUp
import androidx.compose.material.icons.outlined.WarningAmber
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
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
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import cl.allerscan.offline.pipeline.AllergenFinding
import cl.allerscan.offline.pipeline.PipelineOutput
import cl.allerscan.offline.pipeline.Verdict
import cl.allerscan.offline.ui.theme.RefractColors

data class VerdictVisuals(
    val title: String,
    val accent: Color,
    val softBg: Color,
    val border: Color,
    val icon: ImageVector,
)

fun verdictVisuals(verdict: Verdict, summaryEs: String = ""): VerdictVisuals = when (verdict) {
    Verdict.APTO -> VerdictVisuals(
        title = "Apto para tu perfil",
        accent = RefractColors.Safe,
        softBg = RefractColors.SafeSoft,
        border = RefractColors.SafeBorder,
        icon = Icons.Outlined.CheckCircle,
    )
    Verdict.PRECAUCION_TRAZAS -> VerdictVisuals(
        title = if (summaryEs.contains("INTOLERANCIA", ignoreCase = true)) {
            "Precaución por intolerancia"
        } else {
            "Precaución por trazas"
        },
        accent = RefractColors.Caution,
        softBg = RefractColors.CautionSoft,
        border = RefractColors.CautionBorder,
        icon = Icons.Outlined.WarningAmber,
    )
    Verdict.NO_APTO -> VerdictVisuals(
        title = "No apto para tu perfil",
        accent = RefractColors.Danger,
        softBg = RefractColors.DangerSoft,
        border = RefractColors.DangerBorder,
        icon = Icons.Outlined.Dangerous,
    )
    Verdict.BLOQUEADO -> VerdictVisuals(
        title = "Veredicto bloqueado",
        accent = RefractColors.Ink2,
        softBg = RefractColors.Paper2,
        border = RefractColors.Rule,
        icon = Icons.Outlined.Block,
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ScanResultCard(
    output: PipelineOutput,
    modifier: Modifier = Modifier,
    feedbackSubmitted: Boolean? = null,
    onFeedback: ((Boolean) -> Unit)? = null,
) {
    val visuals = verdictVisuals(output.verdict, output.summaryEs)
    var showRawText by remember { mutableStateOf(false) }

    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(22.dp),
        colors = CardDefaults.cardColors(containerColor = RefractColors.Light),
        border = BorderStroke(1.dp, visuals.border),
        elevation = CardDefaults.cardElevation(defaultElevation = 1.dp),
    ) {
        Column(modifier = Modifier.padding(18.dp)) {
            // Cabecera semáforo
            Surface(
                color = visuals.softBg,
                shape = RoundedCornerShape(14.dp),
                border = BorderStroke(1.dp, visuals.border),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Row(
                    modifier = Modifier.padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Box(
                        modifier = Modifier
                            .size(40.dp)
                            .background(visuals.accent, CircleShape),
                        contentAlignment = Alignment.Center,
                    ) {
                        Icon(
                            imageVector = visuals.icon,
                            contentDescription = visuals.title,
                            tint = Color.White,
                            modifier = Modifier.size(22.dp),
                        )
                    }
                    Spacer(Modifier.width(12.dp))
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = visuals.title,
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold,
                            color = visuals.accent,
                        )
                        Spacer(Modifier.height(2.dp))
                        Text(
                            text = output.summaryEs,
                            style = MaterialTheme.typography.bodyMedium,
                            color = RefractColors.Ink,
                        )
                    }
                }
            }

            Spacer(Modifier.height(14.dp))

            // Métricas rápidas de ejecución offline
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                MetricPill(label = "Latencia: ${output.metadata.latencyMs} ms")
                if (output.guardrail.ocrConfidence > 0.0) {
                    MetricPill(label = "OCR: ${(output.guardrail.ocrConfidence * 100).toInt()}%")
                }
                MetricPill(label = "Nitidez: ${"%.0f".format(output.guardrail.sharpnessScore)}")
                MetricPill(label = output.metadata.engineUsed)
            }

            // Hallazgos detectados
            if (output.findings.isNotEmpty()) {
                Spacer(Modifier.height(16.dp))
                Text(
                    text = "Hallazgos detectados (${output.findings.size})",
                    style = MaterialTheme.typography.titleMedium,
                    color = RefractColors.Ink,
                )
                Spacer(Modifier.height(8.dp))
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    output.findings.forEach { finding ->
                        FindingRow(finding = finding)
                    }
                }
            }

            // Negaciones detectadas (ej. "libre de gluten")
            if (output.negationsDetected.isNotEmpty()) {
                Spacer(Modifier.height(14.dp))
                Text(
                    text = "Declaraciones de exclusión detectadas",
                    style = MaterialTheme.typography.labelMedium,
                    color = RefractColors.Safe,
                )
                Spacer(Modifier.height(4.dp))
                output.negationsDetected.forEach { neg ->
                    Text(
                        text = "• ${neg.matchedPhrase}",
                        style = MaterialTheme.typography.bodySmall,
                        color = RefractColors.Ink2,
                    )
                }
            }

            // Texto OCR extraído (desplegable)
            if (output.rawIngredientsText.isNotBlank()) {
                Spacer(Modifier.height(10.dp))
                TextButton(
                    onClick = { showRawText = !showRawText },
                    modifier = Modifier.align(Alignment.Start),
                ) {
                    Text(
                        text = if (showRawText) "Ocultar texto OCR" else "Ver texto leído por OCR",
                        color = RefractColors.Accent,
                    )
                    Spacer(Modifier.width(4.dp))
                    Icon(
                        imageVector = if (showRawText) Icons.Outlined.ExpandLess else Icons.Outlined.ExpandMore,
                        contentDescription = null,
                        tint = RefractColors.Accent,
                        modifier = Modifier.size(18.dp),
                    )
                }
                if (showRawText) {
                    Surface(
                        color = RefractColors.Paper2,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(
                            text = output.rawIngredientsText,
                            style = MaterialTheme.typography.bodySmall,
                            color = RefractColors.Ink2,
                            modifier = Modifier.padding(12.dp),
                        )
                    }
                }
            }

            // Feedback local
            if (onFeedback != null) {
                Spacer(Modifier.height(12.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = "¿Fue correcto?",
                        style = MaterialTheme.typography.bodySmall,
                        color = RefractColors.Muted,
                    )
                    Spacer(Modifier.weight(1f))
                    OutlinedButton(
                        onClick = { onFeedback(true) },
                        shape = RoundedCornerShape(999.dp),
                        colors = ButtonDefaults.outlinedButtonColors(
                            containerColor = if (feedbackSubmitted == true) RefractColors.SafeSoft else Color.Transparent,
                            contentColor = RefractColors.Safe,
                        ),
                        border = BorderStroke(1.dp, RefractColors.SafeBorder),
                    ) {
                        Icon(Icons.Outlined.ThumbUp, contentDescription = null, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(6.dp))
                        Text("Sí")
                    }
                    OutlinedButton(
                        onClick = { onFeedback(false) },
                        shape = RoundedCornerShape(999.dp),
                        colors = ButtonDefaults.outlinedButtonColors(
                            containerColor = if (feedbackSubmitted == false) RefractColors.DangerSoft else Color.Transparent,
                            contentColor = RefractColors.Danger,
                        ),
                        border = BorderStroke(1.dp, RefractColors.DangerBorder),
                    ) {
                        Icon(Icons.Outlined.ThumbDown, contentDescription = null, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(6.dp))
                        Text("Error")
                    }
                }
            }
        }
    }
}

@Composable
private fun FindingRow(finding: AllergenFinding) {
    val (badgeText, accent, bg, border) = when (finding.category) {
        "derivado_oculto" -> Quad(
            "Derivado oculto",
            RefractColors.Hidden,
            RefractColors.HiddenSoft,
            RefractColors.HiddenBorder,
        )
        "traza" -> Quad(
            "Traza",
            RefractColors.Caution,
            RefractColors.CautionSoft,
            RefractColors.CautionBorder,
        )
        else -> Quad(
            "Directo",
            RefractColors.Danger,
            RefractColors.DangerSoft,
            RefractColors.DangerBorder,
        )
    }

    Surface(
        color = if (finding.matchesUserProfile) bg else RefractColors.Paper2,
        shape = RoundedCornerShape(12.dp),
        border = BorderStroke(1.dp, if (finding.matchesUserProfile) border else RefractColors.Rule),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(modifier = Modifier.padding(12.dp)) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text(
                    text = "${finding.allergenNameEs} · ${finding.matchedTerm}",
                    style = MaterialTheme.typography.titleMedium,
                    color = RefractColors.Ink,
                    modifier = Modifier.weight(1f),
                )
                Surface(
                    color = accent,
                    shape = RoundedCornerShape(999.dp),
                ) {
                    Text(
                        text = badgeText,
                        style = MaterialTheme.typography.labelMedium,
                        color = Color.White,
                        modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp),
                    )
                }
            }
            if (finding.matchesUserProfile) {
                Spacer(Modifier.height(4.dp))
                Text(
                    text = "Coincide con tu perfil de restricciones",
                    style = MaterialTheme.typography.labelMedium,
                    color = accent,
                )
            }
            Spacer(Modifier.height(4.dp))
            Text(
                text = finding.explanationEs,
                style = MaterialTheme.typography.bodySmall,
                color = RefractColors.Ink2,
            )
        }
    }
}

@Composable
private fun MetricPill(label: String) {
    Surface(
        color = RefractColors.Paper2,
        shape = RoundedCornerShape(999.dp),
        border = BorderStroke(1.dp, RefractColors.Rule),
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelMedium,
            color = RefractColors.Ink2,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
        )
    }
}

private data class Quad<A, B, C, D>(val first: A, val second: B, val third: C, val fourth: D)
