// Modified for personal use, 2026-12-31
//
//  What the icon shows: the scene while the server starts, then the hand-over.
//
//  It lives in this dylib because that is loaded before anything else, so it can show up even
//  when the test frameworks are not on the device. It only draws and posts notifications; the
//  server side (iCTRLUITests.swift) says what is true and opens the other app:
//    DiveFrontAsk   front -> server   "say where you are"
//    DiveHandState  server -> front   up, m5 (NSNumber), why (NSString: "", "server", "answer", "gone" = automation was stopped)
//    DiveFrontGo    front -> server   last frame reached, open the other app; lines, name, set, long (NSString)
//    DiveHandWent   server -> front   ok (NSNumber)
//
#import "DiveScene.h"
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>

@interface DiveFront : NSObject
@end

static UIWindow *sWin; static DiveScene *sScene;
static BOOL sUp, sM5, sSeen, sWasUp, sHeard, sGone; static NSString *sWhy;
static CFTimeInterval sShown, sOpenAt; static NSInteger sTurn; static BOOL sLong;

static BOOL toolsHere(void) { return NSClassFromString(@"XCTestCase") != nil; }
static BOOL runInstead(id s, SEL c, id a, id b) { return YES; }
static void noRun(id s, SEL c, id a) {}
static void later(NSTimeInterval s, void (^f)(void)) { dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(s * NSEC_PER_SEC)), dispatch_get_main_queue(), f); }

@implementation DiveFront

+ (void)load {
    if (!toolsHere()) {
        // Nothing to run tests with: keep the app itself alive so that it can say so.
        Class d = NSClassFromString(@"_XCTRunnerAppDelegate"); Method m;
        if ((m = class_getInstanceMethod(d, NSSelectorFromString(@"application:didFinishLaunchingWithOptions:")))) { method_setImplementation(m, (IMP)runInstead); }
        if ((m = class_getInstanceMethod(d, NSSelectorFromString(@"runTestsInBackground:")))) { method_setImplementation(m, (IMP)noRun); }
    }
    NSNotificationCenter *nc = [NSNotificationCenter defaultCenter]; NSOperationQueue *q = [NSOperationQueue mainQueue];
    [nc addObserverForName:UISceneDidActivateNotification object:nil queue:q usingBlock:^(NSNotification *n) { if ([n.object isKindOfClass:[UIWindowScene class]]) { [self appear:n.object]; } }];
    [nc addObserverForName:UISceneDidEnterBackgroundNotification object:nil queue:q usingBlock:^(NSNotification *n) { [self leave]; }];
    [nc addObserverForName:@"DiveHandState" object:nil queue:nil usingBlock:^(NSNotification *n) {
        sUp = [n.userInfo[@"up"] boolValue]; sM5 = [n.userInfo[@"m5"] boolValue]; NSString *w = n.userInfo[@"why"]; sHeard = YES; sWasUp = sWasUp || sUp; if ([w isEqualToString:@"gone"]) { sGone = YES; return; } sWhy = !w.length || [w isEqualToString:@"wait"] ? nil : [w isEqualToString:@"answer"] ? kDiveNoAnswer : kDiveNoServer;
    }];
    [nc addObserverForName:@"DiveHandWent" object:nil queue:q usingBlock:^(NSNotification *n) { if (![n.userInfo[@"ok"] boolValue]) { sScene.line = kDiveNoConsole; } else { [[NSUserDefaults standardUserDefaults] removeObjectForKey:@"diveAgainAt"]; } }];
}

/// The words last handed over (iCTRLUITests.swift keeps them), or the first ones.
+ (DiveWords *)words {
    NSUserDefaults *d = [NSUserDefaults standardUserDefaults];
    return [DiveWords name:[d stringForKey:@"diveIntroName"] set:[d stringForKey:@"diveIntroSet"] own:[[d stringForKey:@"diveIntroOwn"] componentsSeparatedByString:@"\n"]];
}

+ (void)appear:(UIWindowScene *)s {
    if (sWin) { return; }                                   // back from a system prompt
    sTurn++; sWin = [[UIWindow alloc] initWithWindowScene:s]; UIViewController *vc = [UIViewController new];
    sScene = [[DiveScene alloc] initWithFrame:sWin.bounds]; vc.view = sScene; sScene.words = [self words]; sWin.rootViewController = vc; sWin.windowLevel = UIWindowLevelAlert - 1; sWin.hidden = NO;
    BOOL was = sWasUp; sUp = sHeard = sGone = NO; [[NSNotificationCenter defaultCenter] postNotificationName:@"DiveFrontAsk" object:nil];
    if (was && !sHeard) { sGone = YES; }                    // it was up and nobody answers any more: the run has ended
    NSUserDefaults *d = [NSUserDefaults standardUserDefaults]; NSTimeInterval at = [NSDate date].timeIntervalSince1970;
    sLong = [DiveWords longAt:at last:[d doubleForKey:@"diveIntroLong"] fresh:!sSeen && !was]; sSeen = YES; if (sLong) { [d setDouble:at forKey:@"diveIntroLong"]; }
    if (!sLong && was && !sGone) { [sScene checks:@"a" move:NO]; }
    sShown = CACurrentMediaTime(); sOpenAt = sShown + (sLong ? [sScene dive] : [sScene quick]);
    [CATransaction flush];                                  // the main thread may be busy from here on
    [self step:sTurn];
}

+ (void)leave { sTurn++; sWin.hidden = YES; sWin = nil; sScene = nil; }

/// Look every 0.1 s until the server is up or there is something to say.
+ (void)step:(NSInteger)turn {
    if (turn != sTurn || !sWin) { return; }
    CFTimeInterval now = CACurrentMediaTime(), t = now - sShown;
    if (!toolsHere() || sGone) { [self again]; return; }
    if (now >= sOpenAt) {
        if (sWhy) { [self stop:sWhy store:NO]; return; }
        if (sUp) { [self done:turn]; return; }
        if (t > 45) { [self stop:kDiveStuck store:NO]; return; }
        if (t > 5 && !sScene.line) { sScene.line = kDiveSlow; }
    }
    later(0.1, ^{ [self step:turn]; });
}

/// Up. Check marks one by one (only true ones), then hand over on this very picture.
+ (void)done:(NSInteger)turn {
    void (^go)(NSString *) = ^(NSString *l) { if (turn == sTurn && sWin) { [[NSNotificationCenter defaultCenter] postNotificationName:@"DiveFrontGo" object:nil userInfo:@{@"lines": l, @"name": sScene.words.nameKey, @"set": sScene.words.setKey, @"long": sLong ? @"1" : @"0"}]; } };
    if (!sLong) { [sScene checks:@"a" move:YES]; go(@"a"); return; }                                  // the picture already stood for 0.8 s
    [sScene checks:@"0" move:YES];
    later(0.42, ^{
        if (turn != sTurn) { return; }
        NSString *l = sM5 ? @"01" : @"0"; [sScene checks:l move:YES];
        later(sM5 ? 0.42 : 0, ^{ if (turn != sTurn) { return; } NSString *z = [l stringByAppendingString:@"2"]; [sScene checks:z move:YES]; later(0.4, ^{ go(z); }); });
    });
}

/// Automation cannot be started again inside a running process. Run the owner's shortcut (it prepares the phone and
/// opens this app) and end, so that what it opens is a fresh one. Once: if that did not help, say so and stay.
+ (void)again {
    NSUserDefaults *d = [NSUserDefaults standardUserDefaults]; NSTimeInterval at = [NSDate date].timeIntervalSince1970, last = [d doubleForKey:@"diveAgainAt"];
    if (at >= last && at - last < 180) { [d removeObjectForKey:@"diveAgainAt"]; [self stop:toolsHere() ? kDiveStuck : kDiveNoTools store:YES]; return; }
    [d setDouble:at forKey:@"diveAgainAt"]; [d synchronize]; sScene.line = kDiveAgain;
    [[UIApplication sharedApplication] openURL:[NSURL URLWithString:@"shortcuts://run-shortcut?name=%EB%8B%A4%EC%9D%B4%EB%B8%8C%20%EC%BC%9C%EA%B8%B0"] options:@{} completionHandler:^(BOOL ok) {
        if (ok) { later(0.4, ^{ exit(0); }); } else { [self stop:toolsHere() ? kDiveStuck : kDiveNoTools store:YES]; }
    }];
}

/// Did not start: stay here and say what to do.
+ (void)stop:(NSString *)why store:(BOOL)store {
    [sScene fold]; sScene.line = [NSString stringWithFormat:@"%@ %@", sScene.words.trouble, why]; NSArray<NSString *> *t = store ? @[kDiveStore, kDiveLook] : @[kDiveLook];
    [sScene buttons:t tap:^(NSInteger i) { [self open:store && i == 0 ? @[@"shortcuts://run-shortcut?name=%EB%8B%A4%EC%9D%B4%EB%B8%8C%20%EC%BC%9C%EA%B8%B0", @"sidestore://"] : @[@"akashadive://look", @"akashaconsole://dive"]]; }];
}
+ (void)open:(NSArray<NSString *> *)urls {
    if (!urls.count) { sScene.line = kDiveNoApp; return; }
    [[UIApplication sharedApplication] openURL:[NSURL URLWithString:urls[0]] options:@{} completionHandler:^(BOOL ok) { if (!ok) { [self open:urls.count > 1 ? @[urls[1]] : @[]]; } }];
}
@end
