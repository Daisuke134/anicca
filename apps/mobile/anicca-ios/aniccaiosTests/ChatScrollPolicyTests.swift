import Testing
import Foundation
import CoreGraphics
@testable import aniccaios

/// Focused verification for ChatView reading-position/history preservation and iOS Reduce Motion.
@MainActor
@Suite(.serialized)
struct ChatScrollPolicyTests {

    @Test("initial appear with history jumps once without animation; re-appear preserves reading position")
    func initialAppearAndReappear() {
        var policy = ChatScrollPolicy()
        #expect(policy.onAppear(hasMessages: true) == .scrollToBottom(animated: false))

        // Lay out at the bottom of a tall history (content=1600, viewport=700, offset=900).
        policy.updateGeometry(contentHeight: 1600, contentMaxY: 700, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)

        // Reader scrolls up 260pt into earlier history.
        policy.updateGeometry(contentHeight: 1600, contentMaxY: 960, viewportHeight: 700)
        #expect(!policy.isPinnedToBottom)

        // Returning from another tab or sheet re-triggers onAppear and must not yank to bottom.
        #expect(policy.onAppear(hasMessages: true) == .none)
        #expect(!policy.isPinnedToBottom)
    }

    @Test("incoming assistant reply preserves scrolled-up reading position and flags unread below")
    func incomingReplyWhileReadingHistoryPreservesPosition() {
        let m1 = UUID()
        let m2 = UUID()
        var policy = ChatScrollPolicy()
        policy.updateGeometry(contentHeight: 1500, contentMaxY: 700, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)

        // Slow incremental drag upward (5pt per frame over 16 frames = 80pt) must unpin.
        for step in 1...16 {
            policy.updateGeometry(
                contentHeight: 1500,
                contentMaxY: 700 + CGFloat(step * 5),
                viewportHeight: 700
            )
        }
        #expect(!policy.isPinnedToBottom)

        // Assistant reply arrives while the reader is browsing earlier history.
        let cmd = policy.onMessagesChanged(
            previousCount: 10,
            newCount: 11,
            previousLastID: m1,
            newLastID: m2,
            newLastFromUser: false,
            reduceMotion: false
        )
        #expect(cmd == .none)
        #expect(policy.hasUnreadBelow)
        #expect(policy.showJumpToLatest)

        // Content grows below the viewport from the appended reply; position remains unpinned.
        policy.updateGeometry(contentHeight: 1700, contentMaxY: 980, viewportHeight: 700)
        #expect(!policy.isPinnedToBottom)
        #expect(policy.showJumpToLatest)
    }

    @Test("typing, invite anchor, and keyboard/focus never yank an unpinned reader")
    func secondaryTriggersRespectUnpinnedReader() {
        var policy = ChatScrollPolicy()
        policy.updateGeometry(contentHeight: 1500, contentMaxY: 700, viewportHeight: 700)
        policy.updateGeometry(contentHeight: 1500, contentMaxY: 950, viewportHeight: 700)
        #expect(!policy.isPinnedToBottom)

        #expect(policy.onPendingChanged(pending: 1, reduceMotion: false) == .none)
        #expect(policy.onPendingChanged(pending: 0, reduceMotion: false) == .none)
        #expect(policy.onInviteAnchorChanged() == .none)
        #expect(policy.onKeyboardOrFocus(focused: true) == .none)
        #expect(!policy.isPinnedToBottom)
    }

    @Test("pinned reader follows new messages and respects iOS Reduce Motion")
    func pinnedReaderRespectsReduceMotion() {
        let m1 = UUID()
        let m2 = UUID()
        let m3 = UUID()
        var policy = ChatScrollPolicy()
        policy.updateGeometry(contentHeight: 1200, contentMaxY: 700, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)

        // Reduce Motion OFF -> animated scroll.
        #expect(
            policy.onMessagesChanged(
                previousCount: 5,
                newCount: 6,
                previousLastID: m1,
                newLastID: m2,
                newLastFromUser: false,
                reduceMotion: false
            ) == .scrollToBottom(animated: true)
        )
        #expect(policy.onPendingChanged(pending: 1, reduceMotion: false) == .scrollToBottom(animated: true))
        // Clearing typing indicator does not force a scroll.
        #expect(policy.onPendingChanged(pending: 0, reduceMotion: false) == .none)

        // Reduce Motion ON -> immediate scroll without animation.
        #expect(
            policy.onMessagesChanged(
                previousCount: 6,
                newCount: 7,
                previousLastID: m2,
                newLastID: m3,
                newLastFromUser: false,
                reduceMotion: true
            ) == .scrollToBottom(animated: false)
        )
        #expect(policy.onPendingChanged(pending: 1, reduceMotion: true) == .scrollToBottom(animated: false))
        #expect(!ChatScrollPolicy.shouldAnimate(reduceMotion: true))
        #expect(ChatScrollPolicy.shouldAnimate(reduceMotion: false))
    }

    @Test("long incoming message growing content before scrollTo does not falsely unpin a pinned reader")
    func contentGrowthWhilePinnedDoesNotFalseUnpin() {
        let m1 = UUID()
        let m2 = UUID()
        var policy = ChatScrollPolicy()
        // At bottom: scrollOffset = 1500 - 700 = 800, distanceFromBottom = 0.
        policy.updateGeometry(contentHeight: 1500, contentMaxY: 700, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)

        // Long 240pt reply lays out before scrollTo executes: scrollOffset stays 800, maxY jumps to 940.
        policy.updateGeometry(contentHeight: 1740, contentMaxY: 940, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)

        #expect(
            policy.onMessagesChanged(
                previousCount: 10,
                newCount: 11,
                previousLastID: m1,
                newLastID: m2,
                newLastFromUser: false,
                reduceMotion: true
            ) == .scrollToBottom(animated: false)
        )
    }

    @Test("explicit user send or jump-to-latest re-pins cleanly without mid-flight unpin")
    func explicitSendAndJumpToLatestRePinAndRespectReduceMotion() {
        let m1 = UUID()
        let m2 = UUID()
        let m3 = UUID()
        var policy = ChatScrollPolicy()
        policy.updateGeometry(contentHeight: 1600, contentMaxY: 700, viewportHeight: 700)
        // Reader scrolls up 300pt (scrollOffset = 600).
        policy.updateGeometry(contentHeight: 1600, contentMaxY: 1000, viewportHeight: 700)
        #expect(!policy.isPinnedToBottom)

        // Incoming reply arrives while scrolled up -> unread indicator turns on.
        #expect(
            policy.onMessagesChanged(
                previousCount: 10,
                newCount: 11,
                previousLastID: m1,
                newLastID: m2,
                newLastFromUser: false,
                reduceMotion: true
            ) == .none
        )
        #expect(policy.showJumpToLatest)

        // User taps jump to latest with Reduce Motion enabled -> immediate scroll, re-pinned.
        #expect(policy.jumpToLatest(reduceMotion: true) == .scrollToBottom(animated: false))
        #expect(policy.isPinnedToBottom)
        #expect(!policy.showJumpToLatest)

        // Intermediate frame while scrolling downward from offset 600 -> 720 must remain pinned.
        policy.updateGeometry(contentHeight: 1600, contentMaxY: 880, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)

        // Reach bottom, then scroll up again and send an explicit user message.
        policy.updateGeometry(contentHeight: 1600, contentMaxY: 700, viewportHeight: 700)
        policy.updateGeometry(contentHeight: 1600, contentMaxY: 980, viewportHeight: 700)
        #expect(!policy.isPinnedToBottom)

        #expect(
            policy.onMessagesChanged(
                previousCount: 11,
                newCount: 12,
                previousLastID: m2,
                newLastID: m3,
                newLastFromUser: true,
                reduceMotion: false
            ) == .scrollToBottom(animated: true)
        )
        #expect(policy.isPinnedToBottom)
        // Mid-flight frame moving down after user send must stay pinned.
        policy.updateGeometry(contentHeight: 1680, contentMaxY: 960, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)
    }

    @Test("scrolling manually back to bottom clears unread state and re-pins")
    func manualScrollBackToBottomRepins() {
        let m1 = UUID()
        let m2 = UUID()
        let tracker = ChatScrollTracker()
        #expect(tracker.onAppear(messageCount: 8, lastMessageID: m1) == .scrollToBottom(animated: false))
        tracker.updateViewportHeight(700)
        tracker.updateContentFrame(CGRect(x: 0, y: -900, width: 390, height: 1600))
        #expect(!tracker.showJumpToLatest)

        // Scroll up 250pt into history.
        tracker.updateContentFrame(CGRect(x: 0, y: -650, width: 390, height: 1600))
        #expect(tracker.onMessagesChanged(count: 9, lastID: m2, lastFromUser: false, reduceMotion: false) == .none)
        #expect(tracker.showJumpToLatest)

        // Scroll manually back within bottom threshold (distanceFromBottom = 20 <= 48).
        tracker.updateContentFrame(CGRect(x: 0, y: -880, width: 390, height: 1600))
        #expect(!tracker.showJumpToLatest)
        #expect(tracker.policy.isPinnedToBottom)
    }

    @Test("content shrinking while pinned updates anchor so subsequent scroll-up still unpins")
    func contentShrinkUpdatesPinnedAnchor() {
        var policy = ChatScrollPolicy()
        // Typing bubble visible: content=1540, viewport=700, offset=840.
        policy.updateGeometry(contentHeight: 1540, contentMaxY: 700, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)
        // Typing bubble removed: content=1500, viewport=700, offset=800.
        policy.updateGeometry(contentHeight: 1500, contentMaxY: 700, viewportHeight: 700)
        #expect(policy.isPinnedToBottom)
        // Reader drags up 80pt (offset=720, maxY=780).
        policy.updateGeometry(contentHeight: 1500, contentMaxY: 780, viewportHeight: 700)
        #expect(!policy.isPinnedToBottom)
    }
}
