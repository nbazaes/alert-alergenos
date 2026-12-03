package cl.allerscan.offline

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import cl.allerscan.offline.ui.AllerScanApp
import cl.allerscan.offline.ui.theme.AllerScanTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val repository = (application as AllerScanApplication).repository
        setContent {
            AllerScanTheme {
                AllerScanApp(repository = repository)
            }
        }
    }
}
