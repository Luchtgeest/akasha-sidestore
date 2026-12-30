// Modified for personal use, 2026-12-31
#import <UIKit/UIKit.h>
#import "DiveWords.h"

NS_ASSUME_NONNULL_BEGIN

/// The underwater scene. The very same file is built into both apps so that the last frame of one
/// is the first frame of the other. Everything is Core Animation, committed at once: it keeps
/// moving even while the main thread is busy starting something.
@interface DiveScene : UIView
/// YES while the fan is open (deep under water).
@property (nonatomic, readonly) BOOL deep;
/// The name and the lines. Set before anything is shown.
@property (nonatomic, strong) DiveWords *words;
/// Plain words under the name (waiting, trouble). Setting it removes the checked lines.
@property (nonatomic, copy, nullable) NSString *line;
/// Checked lines under the name, "0", "01", "012" or "a" (already running) - see DiveWords.h. New ones slide in
/// when `move`. Say only what is true: the caller knows, the scene does not.
- (void)checks:(NSString *)which move:(BOOL)move;
/// The checked lines now on the picture.
@property (nonatomic, readonly) NSString *shown;
/// Still picture: deep water, open fan. No motion.
- (void)still;
/// Folded fan jumps in, sinks and opens. Returns the seconds until the fan is open.
- (NSTimeInterval)dive;
/// Already running: straight to the deep scene, one line. Returns the seconds until it has been read (0.8).
- (NSTimeInterval)quick;
/// Fold the fan (could not start).
- (void)fold;
/// Up to two buttons at the bottom; nil removes them.
- (void)buttons:(nullable NSArray<NSString *> *)titles tap:(nullable void (^)(NSInteger index))tap;
@end

NS_ASSUME_NONNULL_END
