package cl.allerscan.offline.pipeline

import java.io.BufferedReader
import java.io.InputStream
import java.io.InputStreamReader

data class TokenizedInput(
    val inputIds: LongArray,
    val attentionMask: LongArray,
)

/**
 * Tokenizador WordPiece en Kotlin puro compatible con BETO
 * (`dccuchile/bert-base-spanish-wwm-cased`):
 * - Mantiene mayúsculas y tildes (`do_lower_case = false`, `strip_accents = false`).
 * - Resuelve `[PAD]` dinámicamente desde vocab.txt (ID = 1 en BETO, nunca 0).
 */
class WordPieceTokenizer(
    private val vocab: Map<String, Int>,
    val maxLength: Int = 256,
) {
    val clsId: Int = vocab["[CLS]"] ?: 4
    val sepId: Int = vocab["[SEP]"] ?: 5
    val unkId: Int = vocab["[UNK]"] ?: 3
    val padId: Int = vocab["[PAD]"] ?: 1

    fun encode(text: String): TokenizedInput {
        val basicTokens = basicTokenize(text)
        val wordPieceIds = mutableListOf<Int>()
        wordPieceIds.add(clsId)

        val maxContentTokens = (maxLength - 2).coerceAtLeast(0)
        outer@ for (token in basicTokens) {
            val subIds = wordPieceTokenize(token)
            for (id in subIds) {
                if (wordPieceIds.size - 1 >= maxContentTokens) break@outer
                wordPieceIds.add(id)
            }
        }
        wordPieceIds.add(sepId)

        val inputIds = LongArray(maxLength) { padId.toLong() }
        val attentionMask = LongArray(maxLength) { 0L }

        val count = minOf(wordPieceIds.size, maxLength)
        for (i in 0 until count) {
            inputIds[i] = wordPieceIds[i].toLong()
            attentionMask[i] = 1L
        }

        return TokenizedInput(inputIds = inputIds, attentionMask = attentionMask)
    }

    private fun basicTokenize(text: String): List<String> {
        val cleaned = cleanText(text)
        val result = mutableListOf<String>()
        val current = StringBuilder()

        for (ch in cleaned) {
            when {
                ch.isWhitespace() -> {
                    if (current.isNotEmpty()) {
                        result.add(current.toString())
                        current.setLength(0)
                    }
                }
                isPunctuation(ch) -> {
                    if (current.isNotEmpty()) {
                        result.add(current.toString())
                        current.setLength(0)
                    }
                    result.add(ch.toString())
                }
                else -> current.append(ch)
            }
        }
        if (current.isNotEmpty()) {
            result.add(current.toString())
        }
        return result
    }

    private fun wordPieceTokenize(token: String): List<Int> {
        if (token.length > 100) return listOf(unkId)
        vocab[token]?.let { return listOf(it) }

        val outputIds = mutableListOf<Int>()
        var start = 0
        val chars = token.length

        while (start < chars) {
            var end = chars
            var curSubId: Int? = null
            while (start < end) {
                val substr = if (start > 0) "##${token.substring(start, end)}" else token.substring(start, end)
                val id = vocab[substr]
                if (id != null) {
                    curSubId = id
                    break
                }
                end--
            }
            if (curSubId == null) {
                return listOf(unkId)
            }
            outputIds.add(curSubId)
            start = end
        }
        return outputIds
    }

    private fun cleanText(text: String): String {
        val sb = StringBuilder(text.length)
        for (ch in text) {
            val code = ch.code
            if (code == 0 || code == 0xFFFD || isControl(ch)) continue
            if (ch.isWhitespace()) sb.append(' ') else sb.append(ch)
        }
        return sb.toString()
    }

    private fun isControl(ch: Char): Boolean {
        if (ch == '\t' || ch == '\n' || ch == '\r') return false
        val type = Character.getType(ch)
        return type == Character.CONTROL.toInt() || type == Character.FORMAT.toInt()
    }

    private fun isPunctuation(ch: Char): Boolean {
        val code = ch.code
        if ((code in 33..47) || (code in 58..64) || (code in 91..96) || (code in 123..126)) {
            return true
        }
        val type = Character.getType(ch)
        return type == Character.CONNECTOR_PUNCTUATION.toInt() ||
            type == Character.DASH_PUNCTUATION.toInt() ||
            type == Character.START_PUNCTUATION.toInt() ||
            type == Character.END_PUNCTUATION.toInt() ||
            type == Character.INITIAL_QUOTE_PUNCTUATION.toInt() ||
            type == Character.FINAL_QUOTE_PUNCTUATION.toInt() ||
            type == Character.OTHER_PUNCTUATION.toInt()
    }

    companion object {
        fun fromStream(inputStream: InputStream, maxLength: Int = 256): WordPieceTokenizer {
            val vocab = HashMap<String, Int>(32000)
            BufferedReader(InputStreamReader(inputStream, Charsets.UTF_8)).use { reader ->
                var idx = 0
                var line = reader.readLine()
                while (line != null) {
                    if (line.isNotEmpty()) {
                        vocab[line] = idx
                    }
                    idx++
                    line = reader.readLine()
                }
            }
            return WordPieceTokenizer(vocab = vocab, maxLength = maxLength)
        }
    }
}
