package cl.allerscan.offline.pipeline

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class PipelineUnitTest {

    private fun loadRealTaxonomy(): MinsalTaxonomyMatcher {
        val candidates = listOf(
            File("src/main/assets/taxonomy_minsal_v1.json"),
            File("app/src/main/assets/taxonomy_minsal_v1.json"),
        )
        val file = candidates.first { it.exists() }
        return MinsalTaxonomyMatcher.fromJsonString(file.readText(Charsets.UTF_8))
    }

    private fun loadRealTokenizer(): WordPieceTokenizer {
        val candidates = listOf(
            File("src/main/assets/beto/vocab.txt"),
            File("app/src/main/assets/beto/vocab.txt"),
        )
        val file = candidates.first { it.exists() }
        return file.inputStream().use { WordPieceTokenizer.fromStream(it, maxLength = 256) }
    }

    @Test
    fun wordPieceTokenizer_usesBetoPadId1_andPreservesCasingAndAccents() {
        val tokenizer = loadRealTokenizer()
        assertEquals("BETO [PAD] debe ser ID 1", 1, tokenizer.padId)

        val encoded = tokenizer.encode("Ingredientes: azúcar, suero de leche, maní.")
        assertEquals(256, encoded.inputIds.size)
        assertEquals(256, encoded.attentionMask.size)
        assertEquals(tokenizer.clsId.toLong(), encoded.inputIds[0])

        val activeCount = encoded.attentionMask.count { it == 1L }
        assertTrue("Debe haber tokens activos", activeCount > 5)
        assertEquals(tokenizer.sepId.toLong(), encoded.inputIds[activeCount - 1])
        assertEquals(tokenizer.padId.toLong(), encoded.inputIds[activeCount])
        assertEquals(0L, encoded.attentionMask[activeCount])
    }

    @Test
    fun taxonomyMatcher_detectsHiddenDerivativesTracesAndNegations() {
        val matcher = loadRealTaxonomy()

        val text = "Ingredientes: harina de arroz, caseinato de sodio, lecitina de soya. " +
            "Puede contener trazas de maní. Producto libre de gluten."
        val (findings, negations) = matcher.analyzeText(
            rawText = text,
            userAllergenCodes = setOf("leche", "mani", "gluten"),
        )

        val hiddenMilk = findings.find { it.allergenCode == "leche" && it.category == "derivado_oculto" }
        assertNotNull("Debe detectar caseinato de sodio como derivado oculto de leche", hiddenMilk)
        assertTrue(hiddenMilk!!.matchesUserProfile)

        val hiddenSoy = findings.find { it.allergenCode == "soya" && it.category == "derivado_oculto" }
        assertNotNull("Debe detectar lecitina de soya como derivado oculto de soya", hiddenSoy)
        assertFalse(hiddenSoy!!.matchesUserProfile)

        val peanutTrace = findings.find { it.allergenCode == "mani" && it.category == "traza" }
        assertNotNull("Debe detectar trazas de maní", peanutTrace)

        val glutenDirect = findings.find { it.allergenCode == "gluten" }
        assertEquals("No debe marcar gluten cuando dice 'libre de gluten'", null, glutenDirect)
        assertTrue(negations.any { it.allergenCode == "gluten" })
    }

    @Test
    fun sanitaryGuardrail_blocksBlurryDarkOverexposedAndLowOcrConfidence() {
        val blurry = SanitaryGuardrail.evaluatePreExtraction(
            ImageQualityMetrics(
                validImage = true,
                width = 1080,
                height = 720,
                sharpnessScore = 18.0,
                brightnessMean = 120.0,
                contrastStd = 40.0,
            ),
        )
        assertFalse(blurry.passed)
        assertTrue(blurry.blockedReason!!.contains("borrosa"))

        val dark = SanitaryGuardrail.evaluatePreExtraction(
            ImageQualityMetrics(
                validImage = true,
                width = 1080,
                height = 720,
                sharpnessScore = 150.0,
                brightnessMean = 15.0,
                contrastStd = 35.0,
            ),
        )
        assertFalse(dark.passed)
        assertTrue(dark.blockedReason!!.contains("iluminación"))

        val validPre = SanitaryGuardrail.evaluatePreExtraction(
            ImageQualityMetrics(
                validImage = true,
                width = 1080,
                height = 720,
                sharpnessScore = 180.0,
                brightnessMean = 140.0,
                contrastStd = 45.0,
            ),
        )
        assertTrue(validPre.passed)

        val lowOcr = SanitaryGuardrail.evaluatePostExtraction(
            preGuardrail = validPre,
            isReadable = true,
            unreadableReason = null,
            ocrConfidence = 0.42,
            rawText = "Ingredientes: agua, sal",
        )
        assertFalse(lowOcr.passed)
        assertTrue(lowOcr.blockedReason!!.contains("Confianza de lectura insuficiente"))
    }

    @Test
    fun trafficLightVerdict_respectsProfileAndStrictTraces() {
        val traceFinding = AllergenFinding(
            allergenCode = "mani",
            allergenNameEs = "Maní",
            category = "traza",
            matchedTerm = "maní",
            evidenceSnippet = "Puede contener trazas de maní",
            confidence = 0.95,
            matchesUserProfile = true,
            explanationEs = "Trazas de maní",
        )

        val (cautionVerdict, _) = AllerScanPipeline.computeTrafficLightVerdict(
            findings = listOf(traceFinding),
            userAllergenCodes = setOf("mani"),
            strictTraces = false,
        )
        assertEquals(Verdict.PRECAUCION_TRAZAS, cautionVerdict)

        val (strictVerdict, _) = AllerScanPipeline.computeTrafficLightVerdict(
            findings = listOf(traceFinding),
            userAllergenCodes = setOf("mani"),
            strictTraces = true,
        )
        assertEquals(Verdict.NO_APTO, strictVerdict)

        val (aptoVerdict, _) = AllerScanPipeline.computeTrafficLightVerdict(
            findings = listOf(traceFinding.copy(matchesUserProfile = false)),
            userAllergenCodes = setOf("leche"),
            strictTraces = true,
        )
        assertEquals(Verdict.APTO, aptoVerdict)
    }

    @Test
    fun intoleranceOnly_returnsAmberCautionInsteadOfRedAlert() {
        val milkDirect = AllergenFinding(
            allergenCode = "leche",
            allergenNameEs = "Leche y derivados (incl. lactosa)",
            category = "directo",
            matchedTerm = "leche",
            evidenceSnippet = "Ingredientes: leche descremada",
            confidence = 0.95,
            matchesUserProfile = true,
            explanationEs = "Ingrediente directo",
        )

        val (intolVerdict, intolSummary) = AllerScanPipeline.computeTrafficLightVerdict(
            findings = listOf(milkDirect),
            userAllergenCodes = setOf("leche"),
            strictTraces = false,
            userSeverities = mapOf("leche" to AllergenSeverity.INTOLERANCIA),
        )
        assertEquals(Verdict.PRECAUCION_TRAZAS, intolVerdict)
        assertTrue(intolSummary.contains("INTOLERANCIA"))

        val (allergyVerdict, _) = AllerScanPipeline.computeTrafficLightVerdict(
            findings = listOf(milkDirect),
            userAllergenCodes = setOf("leche"),
            strictTraces = false,
            userSeverities = mapOf("leche" to AllergenSeverity.ALERGIA),
        )
        assertEquals(Verdict.NO_APTO, allergyVerdict)
    }

    @Test
    fun supplyChainTraceAcrossNewlines_isClassifiedAsTraceNotDirect() {
        val matcher = loadRealTaxonomy()
        val text = "Ingredientes: agua, avena, sal.\n" +
            "No contiene ingredientes lácteos, pero puede compartir cadena de suministro\ncon lácteos."

        val (findings, _) = matcher.analyzeText(text, userAllergenCodes = setOf("leche"))
        val milkFindings = findings.filter { it.allergenCode == "leche" }
        assertTrue("Debe detectar leche como traza", milkFindings.any { it.category == "traza" })
        assertFalse("No debe marcar leche como directo", milkFindings.any { it.category == "directo" })

        val (verdict, _) = AllerScanPipeline.computeTrafficLightVerdict(
            findings = findings,
            userAllergenCodes = setOf("leche"),
            strictTraces = false,
            userSeverities = mapOf("leche" to AllergenSeverity.ALERGIA),
        )
        assertEquals(Verdict.PRECAUCION_TRAZAS, verdict)
    }
}
