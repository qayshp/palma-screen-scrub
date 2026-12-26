package dev.palma.screenscrub

internal fun dispatchAutomation(
    withPrelude: Boolean,
    presentation: OverlayScrubController.PresentationMode,
    prelude: (() -> Unit) -> Unit,
    execute: (OverlayScrubController.PresentationMode) -> Unit,
) {
    val start = { execute(presentation) }
    if (withPrelude) prelude(start) else start()
}
