/*
 * nswindow_util.m — Native macOS window configuration for creature sprite.
 *
 * Finds our process's most recently created window using CGWindowList
 * and configures it to be a true floating sprite.
 *
 * Usage: ./nswindow_util
 */

#import <AppKit/AppKit.h>

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        pid_t ourPID = getpid();

        // Use CGWindowList to find all windows owned by our process
        CFArrayRef windowList = CGWindowListCopyWindowInfo(
            kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements,
            kCGNullWindowID
        );

        if (!windowList) {
            fprintf(stderr, "Error: Could not get window list\n");
            return 1;
        }

        CGWindowID foundWindowID = 0;
        CFIndex count = CFArrayGetCount(windowList);

        // Find the last (most recently created) window belonging to our process
        for (CFIndex i = 0; i < count; i++) {
            CFDictionaryRef info = CFArrayGetValueAtIndex(windowList, i);
            CFNumberRef pidRef = CFDictionaryGetValue(info, kCGWindowOwnerPID);

            pid_t windowPID = 0;
            CFNumberGetValue(pidRef, kCFNumberIntType, &windowPID);

            if (windowPID == ourPID) {
                CFNumberRef widRef = CFDictionaryGetValue(info, kCGWindowNumber);
                CGWindowID wid = 0;
                CFNumberGetValue(widRef, kCFNumberIntType, &wid);

                // Skip tiny windows (like menu bar items)
                CFDictionaryRef bounds = CFDictionaryGetValue(info, kCGWindowBounds);
                if (bounds) {
                    CFNumberRef wRef = CFDictionaryGetValue(bounds, CFSTR("Width"));
                    CGFloat width = 0;
                    CFNumberGetValue(wRef, kCFNumberCGFloatType, &width);
                    if (width > 50) {
                        foundWindowID = wid;
                    }
                }
            }
        }

        CFRelease(windowList);

        if (foundWindowID == 0) {
            fprintf(stderr, "Error: No suitable window found for PID %d\n", ourPID);
            return 1;
        }

        // Now create an NSWindow wrapper around the CGWindowID
        // We can't directly get the NSWindow from CGWindowID, but we can
        // use the window list to find matching NSWindows in NSApp

        // Alternative: iterate NSApp windows and check windowNumber
        NSWindow *target = nil;
        for (NSWindow *window in [NSApp windows]) {
            // Check if this window's content view matches
            // by comparing screen coordinates
            NSRect frame = [window frame];

            // Look for windows that are roughly our size (140x160 area)
            if (frame.size.width >= 100 && frame.size.width <= 200 &&
                frame.size.height >= 100 && frame.size.height <= 200) {
                target = window;
                break;
            }
        }

        if (!target) {
            // Last resort: just configure any visible window we own
            for (NSWindow *window in [NSApp windows]) {
                if ([window isVisible]) {
                    target = window;
                    break;
                }
            }
        }

        if (!target) {
            fprintf(stderr, "Error: Could not find NSWindow to configure\n");
            return 1;
        }

        // Configure the window
        [target setHasShadow:NO];
        [target setBackgroundColor:[NSColor clearColor]];
        [target setOpaque:NO];
        [target setAlphaValue:1.0];
        [target setLevel:kCGFloatingWindowLevel];
        [target setCollectionBehavior:
            NSWindowCollectionBehaviorCanJoinAllSpaces |
            NSWindowCollectionBehaviorStationary |
            NSWindowCollectionBehaviorIgnoresCycle];
        [target setStyleMask:[target styleMask] | NSWindowStyleMaskNonactivatingPanel];
    }

    return 0;
}
