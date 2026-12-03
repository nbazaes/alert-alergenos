package cl.allerscan.offline.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * Tokens visuales Hallmark Refract calibrados desde frontend/src/tokens.css.
 */
object RefractColors {
    val Paper = Color(0xFFFAF9F5)
    val Paper2 = Color(0xFFF4F3EE)
    val Paper3 = Color(0xFFECEAE3)
    val Light = Color(0xFFFEFEFC)

    val Ink = Color(0xFF1D2939)
    val Ink2 = Color(0xFF3B4A5E)
    val Muted = Color(0xFF667385)

    val Rule = Color(0xFFDFE3E8)
    val Rule2 = Color(0xFFEBECEF)

    val Accent = Color(0xFF0073B1)
    val AccentHi = Color(0xFF005B8F)
    val AccentInk = Color(0xFFFCFBF8)
    val AccentSoft = Color(0xFFDCEEF8)

    // Semántica sanitaria del semáforo
    val Safe = Color(0xFF1F7A52)
    val SafeSoft = Color(0xFFE9F7F0)
    val SafeBorder = Color(0xFFA8DEC2)

    val Caution = Color(0xFF9A6700)
    val CautionSoft = Color(0xFFFDF6E3)
    val CautionBorder = Color(0xFFE8CA7A)

    val Danger = Color(0xFFB42318)
    val DangerSoft = Color(0xFFFEF0EE)
    val DangerBorder = Color(0xFFF1ACA4)

    val Hidden = Color(0xFF53389E)
    val HiddenSoft = Color(0xFFF3EFFB)
    val HiddenBorder = Color(0xFFCBBCEE)
}

private val RefractLightScheme = lightColorScheme(
    primary = RefractColors.Accent,
    onPrimary = RefractColors.AccentInk,
    primaryContainer = RefractColors.AccentSoft,
    onPrimaryContainer = RefractColors.AccentHi,
    secondary = RefractColors.Ink2,
    onSecondary = RefractColors.Light,
    background = RefractColors.Paper,
    onBackground = RefractColors.Ink,
    surface = RefractColors.Light,
    onSurface = RefractColors.Ink,
    surfaceVariant = RefractColors.Paper2,
    onSurfaceVariant = RefractColors.Muted,
    outline = RefractColors.Rule,
    error = RefractColors.Danger,
    onError = RefractColors.Light,
)

private val RefractTypography = Typography(
    headlineMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 24.sp,
        lineHeight = 30.sp,
        letterSpacing = (-0.5).sp,
        color = RefractColors.Ink,
    ),
    titleLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 19.sp,
        lineHeight = 25.sp,
        letterSpacing = (-0.2).sp,
        color = RefractColors.Ink,
    ),
    titleMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Medium,
        fontSize = 16.sp,
        lineHeight = 22.sp,
        color = RefractColors.Ink,
    ),
    bodyMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Normal,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        color = RefractColors.Ink2,
    ),
    bodySmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Normal,
        fontSize = 12.sp,
        lineHeight = 17.sp,
        color = RefractColors.Muted,
    ),
    labelMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Medium,
        fontSize = 12.sp,
        lineHeight = 16.sp,
    ),
)

private val RefractShapes = Shapes(
    small = RoundedCornerShape(10.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(22.dp),
)

@Composable
fun AllerScanTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = RefractLightScheme,
        typography = RefractTypography,
        shapes = RefractShapes,
        content = content,
    )
}
