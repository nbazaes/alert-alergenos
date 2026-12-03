package cl.allerscan.offline.data

import android.graphics.Bitmap
import android.net.Uri
import cl.allerscan.offline.pipeline.AllerScanPipeline
import cl.allerscan.offline.pipeline.AllergenCatalogItem
import cl.allerscan.offline.pipeline.AllergenFinding
import cl.allerscan.offline.pipeline.AllergenSeverity
import cl.allerscan.offline.pipeline.GuardrailResult
import cl.allerscan.offline.pipeline.NegationDetected
import cl.allerscan.offline.pipeline.PipelineOutput
import cl.allerscan.offline.pipeline.ScanMetadata
import cl.allerscan.offline.pipeline.Verdict
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

data class ScanRecord(
    val id: Long,
    val createdAtEpochMs: Long,
    val output: PipelineOutput,
)

data class LocalMetricsSummary(
    val totalScans: Int = 0,
    val aptoCount: Int = 0,
    val cautionCount: Int = 0,
    val noAptoCount: Int = 0,
    val blockedCount: Int = 0,
    val blockRatePct: Double = 0.0,
    val avgLatencyMs: Long = 0L,
    val p95LatencyMs: Long = 0L,
    val totalFeedback: Int = 0,
    val positiveFeedbackPct: Double? = null,
)

class AllerScanRepository(
    private val pipeline: AllerScanPipeline,
    private val profileStore: UserProfileStore,
    private val database: AllerScanDatabase,
) {
    private val json = Json { ignoreUnknownKeys = true }

    val profileFlow: Flow<LocalUserProfile> = profileStore.profileFlow

    val catalog: List<AllergenCatalogItem> = pipeline.taxonomyMatcher.getCatalog()

    val taxonomyVersion: String = pipeline.taxonomyMatcher.taxonomy.taxonomyVersion

    val scansFlow: Flow<List<ScanRecord>> = database.scanDao().observeAllScans().map { list ->
        list.map { it.toRecord() }
    }

    val metricsFlow: Flow<LocalMetricsSummary> = combine(
        database.scanDao().observeAllScans(),
        database.feedbackDao().observeAllFeedback(),
    ) { scans, feedbacks ->
        val total = scans.size
        if (total == 0) return@combine LocalMetricsSummary()

        val apto = scans.count { it.verdict == Verdict.APTO.name }
        val caution = scans.count { it.verdict == Verdict.PRECAUCION_TRAZAS.name }
        val noApto = scans.count { it.verdict == Verdict.NO_APTO.name }
        val blocked = scans.count { it.verdict == Verdict.BLOQUEADO.name }
        val latencies = scans.map { it.latencyMs }.sorted()
        val avgLat = latencies.sum() / total
        val p95Idx = ((latencies.size - 1) * 0.95).toInt().coerceIn(0, latencies.lastIndex)
        val p95Lat = latencies[p95Idx]

        val fbCount = feedbacks.size
        val positivePct = if (fbCount > 0) {
            (feedbacks.count { it.isAccurate }.toDouble() / fbCount) * 100.0
        } else {
            null
        }

        LocalMetricsSummary(
            totalScans = total,
            aptoCount = apto,
            cautionCount = caution,
            noAptoCount = noApto,
            blockedCount = blocked,
            blockRatePct = (blocked.toDouble() / total) * 100.0,
            avgLatencyMs = avgLat,
            p95LatencyMs = p95Lat,
            totalFeedback = fbCount,
            positiveFeedbackPct = positivePct,
        )
    }

    suspend fun updateAlias(alias: String) = profileStore.updateAlias(alias)

    suspend fun updateStrictTraces(enabled: Boolean) = profileStore.updateStrictTraces(enabled)

    suspend fun setAllergen(code: String, severity: AllergenSeverity?) =
        profileStore.setAllergen(code, severity)

    suspend fun scanFromUri(
        uri: Uri,
        onStageChanged: (String) -> Unit = {},
    ): ScanRecord {
        val profile = profileFlow.first()
        val output = pipeline.analyzeUri(
            uri = uri,
            userAllergenCodes = profile.selectedAllergens.keys,
            strictTraces = profile.strictTraces,
            userSeverities = profile.selectedAllergens,
            onStageChanged = onStageChanged,
        )
        return persistScan(output)
    }

    suspend fun scanFromBitmap(
        bitmap: Bitmap,
        onStageChanged: (String) -> Unit = {},
    ): ScanRecord {
        val profile = profileFlow.first()
        val output = pipeline.analyzeBitmap(
            bitmap = bitmap,
            userAllergenCodes = profile.selectedAllergens.keys,
            strictTraces = profile.strictTraces,
            userSeverities = profile.selectedAllergens,
            onStageChanged = onStageChanged,
        )
        return persistScan(output)
    }

    suspend fun submitFeedback(scanId: Long, isAccurate: Boolean, comment: String = "") {
        database.feedbackDao().deleteForScan(scanId)
        database.feedbackDao().insert(
            FeedbackEntity(
                scanId = scanId,
                isAccurate = isAccurate,
                comment = comment,
                createdAtEpochMs = System.currentTimeMillis(),
            ),
        )
    }

    suspend fun deleteScan(scanId: Long) {
        database.feedbackDao().deleteForScan(scanId)
        database.scanDao().deleteById(scanId)
    }

    suspend fun clearHistory() {
        database.scanDao().clearAll()
    }

    private suspend fun persistScan(output: PipelineOutput): ScanRecord {
        val now = System.currentTimeMillis()
        val entity = ScanEntity(
            createdAtEpochMs = now,
            status = output.status,
            verdict = output.verdict.name,
            summaryEs = output.summaryEs,
            rawIngredientsText = output.rawIngredientsText,
            findingsJson = json.encodeToString(output.findings),
            negationsJson = json.encodeToString(output.negationsDetected),
            guardrailJson = json.encodeToString(output.guardrail),
            latencyMs = output.metadata.latencyMs,
            engineUsed = output.metadata.engineUsed,
            taxonomyVersion = output.metadata.taxonomyVersion,
            ocrConfidence = output.guardrail.ocrConfidence,
        )
        val id = database.scanDao().insert(entity)
        return ScanRecord(id = id, createdAtEpochMs = now, output = output)
    }

    private fun ScanEntity.toRecord(): ScanRecord {
        val findings = runCatching {
            json.decodeFromString<List<AllergenFinding>>(findingsJson)
        }.getOrDefault(emptyList())
        val negations = runCatching {
            json.decodeFromString<List<NegationDetected>>(negationsJson)
        }.getOrDefault(emptyList())
        val guardrail = runCatching {
            json.decodeFromString<GuardrailResult>(guardrailJson)
        }.getOrDefault(GuardrailResult(passed = status == "completed", ocrConfidence = ocrConfidence))
        val parsedVerdict = runCatching { Verdict.valueOf(verdict) }.getOrDefault(Verdict.BLOQUEADO)

        return ScanRecord(
            id = id,
            createdAtEpochMs = createdAtEpochMs,
            output = PipelineOutput(
                status = status,
                verdict = parsedVerdict,
                guardrail = guardrail,
                rawIngredientsText = rawIngredientsText,
                findings = findings,
                negationsDetected = negations,
                summaryEs = summaryEs,
                metadata = ScanMetadata(
                    latencyMs = latencyMs,
                    engineUsed = engineUsed,
                    taxonomyVersion = taxonomyVersion,
                ),
            ),
        )
    }
}
