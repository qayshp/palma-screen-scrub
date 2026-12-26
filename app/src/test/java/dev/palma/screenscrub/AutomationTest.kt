package dev.palma.screenscrub

import dev.palma.screenscrub.OverlayScrubController.PresentationMode
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class AutomationTest {
    @Test
    fun presentationSurvivesImmediateAndDeferredLaunch() {
        for (wire in listOf(null, "unknown", "t0", "t1", "t2")) {
            val expected = when (wire) {
                "t1" -> PresentationMode.T1_PROGRESSIVE
                "t2" -> PresentationMode.T2_PIPELINED
                else -> PresentationMode.T0_OPAQUE
            }
            for (deferred in listOf(true, false)) {
                val starts = mutableListOf<PresentationMode>()
                var pending: (() -> Unit)? = null
                dispatchAutomation(deferred, PresentationMode.fromWireValue(wire), { pending = it }) {
                    starts.add(it)
                }
                assertEquals(deferred, pending != null)
                if (deferred) {
                    assertTrue(starts.isEmpty())
                    checkNotNull(pending).invoke()
                }
                assertEquals(listOf(expected), starts)
            }
        }
    }

    @Test
    fun extendedHoldOnlyAppliesToDiagnosticSeed() {
        val config = ScrubConfig(diagnosticQuietHoldMs = 45_000L).sanitized()
        assertEquals(15_000L, config.forAutomation("overlay-scrub", 45_000L).diagnosticQuietHoldMs)
        assertEquals(40_000L, config.forAutomation("overlay-seed-hold", 45_000L).diagnosticQuietHoldMs)
        assertEquals(0L, config.forAutomation("overlay-seed-hold", -1L).diagnosticQuietHoldMs)
    }

    @Test
    fun bandEdgesPartitionTheWholeOverlay() {
        for (height in listOf(824, 1648, 1563, 1649)) {
            for (count in 1..64) {
                val edges = (0..count).map { bandBoundary(height, it, count) }
                assertEquals(0, edges.first())
                assertEquals(height, edges.last())
                for ((top, bottom) in edges.zipWithNext()) {
                    assertTrue(bottom - top in (height / count)..((height + count - 1) / count))
                }
            }
        }
    }

    @Test
    fun onlyTheActiveScrubCanReleaseTheGate() {
        try {
            assertTrue(ProductionScrubGate.tryAcquire("first"))
            assertFalse(ProductionScrubGate.tryAcquire("second"))
            ProductionScrubGate.release("second")
            assertFalse(ProductionScrubGate.tryAcquire("second"))
            ProductionScrubGate.release("first")
            assertTrue(ProductionScrubGate.tryAcquire("second"))
        } finally {
            ProductionScrubGate.release("first")
            ProductionScrubGate.release("second")
        }
    }

    @Test
    fun stableProductionProfiles() {
        assertEquals(ScrubProfile.PROGRESSIVE_T2_16X220, ScrubProfile.fromStableId(null))
        assertEquals(ScrubProfile.DEFAULT, ScrubProfile.fromStableId("unknown"))
        assertEquals("t2", ScrubProfile.DEFAULT.presentationMode.wireValue)
        for (profile in ScrubProfile.entries) {
            assertEquals(profile, ScrubProfile.fromStableId(profile.name))
            val fast = profile == ScrubProfile.FAST_T0_16X100_DUP2
            val dwell = if (fast) 100L else 220L
            assertEquals(
                ScrubConfig(blackDwellMs = dwell, whiteDwellMs = dwell, duplicateSubmissions = if (fast) 2 else 1),
                profile.config,
            )
        }
    }
}
