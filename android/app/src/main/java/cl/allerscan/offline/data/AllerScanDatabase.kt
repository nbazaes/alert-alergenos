package cl.allerscan.offline.data

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "scans")
data class ScanEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val createdAtEpochMs: Long,
    val status: String,
    val verdict: String,
    val summaryEs: String,
    val rawIngredientsText: String,
    val findingsJson: String,
    val negationsJson: String,
    val guardrailJson: String,
    val latencyMs: Long,
    val engineUsed: String,
    val taxonomyVersion: String,
    val ocrConfidence: Double,
)

@Entity(tableName = "feedback")
data class FeedbackEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val scanId: Long,
    val isAccurate: Boolean,
    val comment: String = "",
    val createdAtEpochMs: Long,
)

@Dao
interface ScanDao {
    @Query("SELECT * FROM scans ORDER BY createdAtEpochMs DESC")
    fun observeAllScans(): Flow<List<ScanEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(scan: ScanEntity): Long

    @Query("DELETE FROM scans WHERE id = :scanId")
    suspend fun deleteById(scanId: Long)

    @Query("DELETE FROM scans")
    suspend fun clearAll()
}

@Dao
interface FeedbackDao {
    @Query("SELECT * FROM feedback ORDER BY createdAtEpochMs DESC")
    fun observeAllFeedback(): Flow<List<FeedbackEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(feedback: FeedbackEntity): Long

    @Query("DELETE FROM feedback WHERE scanId = :scanId")
    suspend fun deleteForScan(scanId: Long)
}

@Database(
    entities = [ScanEntity::class, FeedbackEntity::class],
    version = 1,
    exportSchema = false,
)
abstract class AllerScanDatabase : RoomDatabase() {
    abstract fun scanDao(): ScanDao
    abstract fun feedbackDao(): FeedbackDao

    companion object {
        fun create(context: Context): AllerScanDatabase =
            Room.databaseBuilder(
                context.applicationContext,
                AllerScanDatabase::class.java,
                "allerscan_offline.db",
            ).build()
    }
}
