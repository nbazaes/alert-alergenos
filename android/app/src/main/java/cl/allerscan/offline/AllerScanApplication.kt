package cl.allerscan.offline

import android.app.Application
import cl.allerscan.offline.data.AllerScanDatabase
import cl.allerscan.offline.data.AllerScanRepository
import cl.allerscan.offline.data.UserProfileStore
import cl.allerscan.offline.pipeline.AllerScanPipeline
import cl.allerscan.offline.pipeline.MinsalTaxonomyMatcher

class AllerScanApplication : Application() {

    lateinit var repository: AllerScanRepository
        private set

    override fun onCreate() {
        super.onCreate()
        val taxonomyJson = assets.open("taxonomy_minsal_v1.json").bufferedReader().use { it.readText() }
        val taxonomyMatcher = MinsalTaxonomyMatcher.fromJsonString(taxonomyJson)
        val pipeline = AllerScanPipeline(
            context = this,
            taxonomyMatcher = taxonomyMatcher,
        )
        val profileStore = UserProfileStore(this)
        val database = AllerScanDatabase.create(this)
        repository = AllerScanRepository(
            pipeline = pipeline,
            profileStore = profileStore,
            database = database,
        )
    }
}
