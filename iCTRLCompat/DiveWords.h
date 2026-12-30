// Modified for personal use, 2026-12-31
#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

/// Every word of the intro, in one place (the table is in DiveWords.m). The same file is built into both apps.
@interface DiveWords : NSObject
/// name: "en" "ko". set: "job" "en" "sly" "sea" "spy" "eng" or "my" with up to three lines of one's own.
/// Anything unknown falls back to "en" and "job".
+ (instancetype)name:(nullable NSString *)name set:(nullable NSString *)set own:(nullable NSArray<NSString *> *)own NS_SWIFT_NAME(init(name:set:own:));
@property (nonatomic, readonly) NSString *nameKey, *setKey, *title;
/// Each with a check mark: 0 the server is really up, 1 the computer has really called, 2 ready.
@property (nonatomic, readonly) NSArray<NSString *> *lines;
/// The one line of the short intro (already running).
@property (nonatomic, readonly) NSString *again;
/// Could not start; the reason follows.
@property (nonatomic, readonly) NSString *trouble;
/// One's own lines, cleaned: one line each, at most 24 characters.
+ (NSArray<NSString *> *)clean:(nullable NSArray<NSString *> *)own;
/// Long or short: the long intro every thirty minutes and whenever the server starts anew.
+ (BOOL)longAt:(NSTimeInterval)now last:(NSTimeInterval)last fresh:(BOOL)fresh;
@end

// Without a check mark
extern NSString *const kDiveSlow, *const kDiveNoTools, *const kDiveStuck, *const kDiveAgain, *const kDiveNoServer, *const kDiveNoAnswer, *const kDiveNoConsole, *const kDiveNoApp, *const kDiveStore, *const kDiveLook;

NS_ASSUME_NONNULL_END
