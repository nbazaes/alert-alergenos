package cl.allerscan.offline.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Analytics
import androidx.compose.material.icons.outlined.DocumentScanner
import androidx.compose.material.icons.outlined.History
import androidx.compose.material.icons.outlined.PersonOutline
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavDestination.Companion.hierarchy
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import cl.allerscan.offline.data.AllerScanRepository
import cl.allerscan.offline.data.LocalMetricsSummary
import cl.allerscan.offline.data.LocalUserProfile
import cl.allerscan.offline.ui.history.HistoryScreen
import cl.allerscan.offline.ui.metrics.MetricsScreen
import cl.allerscan.offline.ui.profile.ProfileScreen
import cl.allerscan.offline.ui.scanner.ScannerScreen
import cl.allerscan.offline.ui.scanner.ScannerViewModel
import cl.allerscan.offline.ui.theme.RefractColors
import kotlinx.coroutines.launch

private enum class AppDestination(
    val route: String,
    val label: String,
    val icon: ImageVector,
) {
    SCANNER("scanner", "Escáner", Icons.Outlined.DocumentScanner),
    PROFILE("profile", "Perfil", Icons.Outlined.PersonOutline),
    HISTORY("history", "Historial", Icons.Outlined.History),
    METRICS("metrics", "Métricas", Icons.Outlined.Analytics),
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AllerScanApp(repository: AllerScanRepository) {
    val navController = rememberNavController()
    val scope = rememberCoroutineScope()
    val scannerViewModel: ScannerViewModel = viewModel(factory = ScannerViewModel.Factory(repository))

    val profile by repository.profileFlow.collectAsState(initial = LocalUserProfile())
    val scans by repository.scansFlow.collectAsState(initial = emptyList())
    val metrics by repository.metricsFlow.collectAsState(initial = LocalMetricsSummary())

    Scaffold(
        containerColor = RefractColors.Paper,
        topBar = {
            Surface(color = RefractColors.Paper) {
                TopAppBar(
                    colors = TopAppBarDefaults.topAppBarColors(
                        containerColor = RefractColors.Paper,
                        titleContentColor = RefractColors.Ink,
                    ),
                    title = {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                text = "AllerScan AI",
                                style = MaterialTheme.typography.titleLarge,
                            )
                            Spacer(Modifier.width(10.dp))
                            Surface(
                                color = RefractColors.SafeSoft,
                                shape = RoundedCornerShape(999.dp),
                                border = BorderStroke(1.dp, RefractColors.SafeBorder),
                            ) {
                                Text(
                                    text = "100% Offline",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = RefractColors.Safe,
                                    modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp),
                                )
                            }
                        }
                    },
                )
            }
        },
        bottomBar = {
            Surface(color = RefractColors.Paper) {
                androidx.compose.foundation.layout.Column {
                    HorizontalDivider(color = RefractColors.Rule)
                    NavigationBar(
                        containerColor = RefractColors.Paper,
                        tonalElevation = 0.dp,
                    ) {
                        val navBackStackEntry by navController.currentBackStackEntryAsState()
                        val currentDestination = navBackStackEntry?.destination
                        AppDestination.entries.forEach { dest ->
                            val selected = currentDestination?.hierarchy?.any { it.route == dest.route } == true
                            NavigationBarItem(
                                selected = selected,
                                onClick = {
                                    navController.navigate(dest.route) {
                                        popUpTo(navController.graph.findStartDestination().id) {
                                            saveState = true
                                        }
                                        launchSingleTop = true
                                        restoreState = true
                                    }
                                },
                                icon = { Icon(dest.icon, contentDescription = dest.label) },
                                label = { Text(dest.label) },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = RefractColors.Accent,
                                    selectedTextColor = RefractColors.Accent,
                                    indicatorColor = RefractColors.AccentSoft,
                                    unselectedIconColor = RefractColors.Muted,
                                    unselectedTextColor = RefractColors.Muted,
                                ),
                            )
                        }
                    }
                }
            }
        },
    ) { innerPadding ->
        NavHost(
            navController = navController,
            startDestination = AppDestination.SCANNER.route,
            modifier = Modifier.padding(innerPadding),
        ) {
            composable(AppDestination.SCANNER.route) {
                ScannerScreen(
                    viewModel = scannerViewModel,
                    profile = profile,
                    onNavigateToProfile = {
                        navController.navigate(AppDestination.PROFILE.route) {
                            launchSingleTop = true
                        }
                    },
                )
            }
            composable(AppDestination.PROFILE.route) {
                ProfileScreen(
                    profile = profile,
                    catalog = repository.catalog,
                    taxonomyVersion = repository.taxonomyVersion,
                    onUpdateAlias = { alias -> scope.launch { repository.updateAlias(alias) } },
                    onToggleStrictTraces = { enabled -> scope.launch { repository.updateStrictTraces(enabled) } },
                    onSelectAllergen = { code, severity ->
                        scope.launch { repository.setAllergen(code, severity) }
                    },
                )
            }
            composable(AppDestination.HISTORY.route) {
                HistoryScreen(
                    scans = scans,
                    onDeleteScan = { id -> scope.launch { repository.deleteScan(id) } },
                    onClearAll = { scope.launch { repository.clearHistory() } },
                )
            }
            composable(AppDestination.METRICS.route) {
                MetricsScreen(
                    metrics = metrics,
                    taxonomyVersion = repository.taxonomyVersion,
                )
            }
        }
    }
}
