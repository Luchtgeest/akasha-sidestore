// Modified for personal use, 2026-12-31
#import "DiveWords.h"

NSString *const kDiveSlow = @"처음 켤 때는 조금 걸려요. 아이폰이 암호를 물으면 넣어 주세요.";
NSString *const kDiveNoTools = @"저절로 켜 봤지만 안 됐어요. 와이파이에서 아래 단추를 눌러 주세요.";
NSString *const kDiveAgain = @"다시 켜는 중이에요. 아이폰이 암호를 물으면 넣어 주세요.";
NSString *const kDiveStuck = @"앱을 위로 밀어 끈 다음 다시 눌러 주세요.";
NSString *const kDiveNoServer = @"시험 서버가 켜지지 않았어요. 앱을 위로 밀어 끈 다음 다시 눌러 주세요.";
NSString *const kDiveNoAnswer = @"아이폰이 자동 조작을 아직 허락하지 않았어요. 암호를 물으면 넣고 다시 눌러 주세요.";
NSString *const kDiveNoConsole = @"켜졌지만 콘솔 앱을 못 열었어요. 홈 화면에서 Akasha Console을 눌러 주세요.";
NSString *const kDiveNoApp = @"앱을 못 열었어요. 홈 화면에서 눌러 주세요.";
NSString *const kDiveStore = @"다이브 켜기";
NSString *const kDiveLook = @"손 없이 다이브 보기";

/// The last line of "job" goes with the hour.
static NSString *byHour(void) {
    NSInteger h = [[NSCalendar currentCalendar] component:NSCalendarUnitHour fromDate:[NSDate date]];
    return h < 5 ? @"이 시간엔 제가 야근할게요" : h < 9 ? @"커피는 대표님이, 일은 제가" : h < 12 ? @"오늘은 뭐부터 치울까요?" : h < 14 ? @"점심 드세요, 자리는 제가 볼게요" : h < 18 ? @"졸린 시간엔 저를 쓰세요" : h < 22 ? @"퇴근은 대표님만 하세요" : @"남은 일은 두고 주무세요";
}

/// key: up, computer, ready ("" = by the hour), short, trouble
static NSDictionary<NSString *, NSArray<NSString *> *> *table(void) {
    return @{
        @"job": @[@"비서, 출근했습니다", @"M5와 연결됐습니다", @"", @"부르셨어요?", @"출근길이 막혔어요."],
        @"en": @[@"비서 출근", @"M5 연결", @"지시 대기", @"대기 중", @"출근 실패."],
        @"sly": @[@"저 왔어요, 기다리셨죠?", @"M5도 깨워 놨어요", @"이제 손 하나 까딱 마세요", @"어라, 또 저예요", @"저 아직 문밖이에요."],
        @"sea": @[@"숨 참고, 입수", @"M5 신호 잡힘", @"무엇이든 건져 올게요", @"이미 물속이에요", @"산소통이 비었어요."],
        @"spy": @[@"요원 투입", @"M5 교신 양호", @"명령만 내리십시오", @"잠복 중", @"투입 실패."],
        @"eng": @[@"Clocked in.", @"M5 is with me.", @"Your move, boss.", @"Miss me?", @"Locked out."],
    };
}

@implementation DiveWords

+ (NSArray<NSString *> *)clean:(NSArray<NSString *> *)own {
    NSMutableArray<NSString *> *r = [NSMutableArray array];
    for (NSString *x in own) {
        if (![x isKindOfClass:[NSString class]]) { continue; }
        NSString *t = [[[x componentsSeparatedByCharactersInSet:[NSCharacterSet newlineCharacterSet]] componentsJoinedByString:@" "] stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceCharacterSet]];
        if (t.length > 24) { t = [t substringWithRange:[t rangeOfComposedCharacterSequencesForRange:NSMakeRange(0, 24)]]; }
        if (r.count < 3) { [r addObject:t]; }
    }
    return r;
}

+ (instancetype)name:(NSString *)name set:(NSString *)set own:(NSArray<NSString *> *)own {
    DiveWords *w = [self new]; NSDictionary *all = table();
    w->_nameKey = [name isEqualToString:@"ko"] ? @"ko" : @"en"; w->_title = [name isEqualToString:@"ko"] ? @"아카샤 다이브" : @"Akasha Dive";
    NSArray<NSString *> *mine = [self clean:own]; BOOL any = NO; for (NSString *x in mine) { if (x.length) { any = YES; } }
    if ([set isEqualToString:@"my"] && any) {
        NSMutableArray<NSString *> *l = [mine mutableCopy]; while (l.count < 3) { [l addObject:@""]; }
        w->_setKey = @"my"; w->_lines = l; w->_trouble = @"아직 못 켰어요."; w->_again = @""; for (NSString *x in l) { if (x.length) { w->_again = x; break; } }
        return w;
    }
    NSString *k = set.length && all[set] ? set : @"job"; NSArray<NSString *> *t = all[k];
    w->_setKey = k; w->_lines = @[t[0], t[1], t[2].length ? t[2] : byHour()]; w->_again = t[3]; w->_trouble = t[4]; return w;
}

+ (BOOL)longAt:(NSTimeInterval)now last:(NSTimeInterval)last fresh:(BOOL)fresh { return fresh || last <= 0 || now < last || now - last >= 30 * 60; }
@end
