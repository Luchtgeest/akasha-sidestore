// Modified for personal use, 2026-12-31
#import "DiveScene.h"
#import <QuartzCore/QuartzCore.h>

static UIColor *hex(unsigned v, CGFloat a) { return [UIColor colorWithRed:((v >> 16) & 255) / 255.0 green:((v >> 8) & 255) / 255.0 blue:(v & 255) / 255.0 alpha:a]; }
static CAMediaTimingFunction *curve(float a, float b, float c, float d) { return [CAMediaTimingFunction functionWithControlPoints:a :b :c :d]; }
static NSValue *at(CGFloat y, CGFloat s) { return [NSValue valueWithCATransform3D:CATransform3DScale(CATransform3DMakeTranslation(0, y, 0), s, s, 1)]; }

// Five blades in a 100 x 62 box; each folds around (50, 12).
static const CGFloat kBlade[5][8] = {
    {61.40, 15.75, 88.00, 24.49, 79.82, 38.66, 58.95, 20.00}, {58.00, 20.95, 76.66, 41.82, 62.49, 50.00, 53.75, 23.40}, {52.45, 23.75, 58.18, 51.15, 41.82, 51.15, 47.55, 23.75},
    {46.25, 23.40, 37.51, 50.00, 23.34, 41.82, 42.00, 20.95}, {41.05, 20.00, 20.18, 38.66, 12.00, 24.49, 38.60, 15.75}};
static const CGFloat kFold[5] = {60, 30, 0, -30, -60};
static const int kOrder[5] = {2, 1, 3, 0, 4};
static const CGFloat kFanW = 170, kFanH = 105.4, kFanAt = 0.41, kSeaAt = 0.46, kSeaH = 2.3, kDeep = 0.24;

@implementation DiveScene {
    CALayer *_sea, *_fan; CAShapeLayer *_wave, *_crest; NSArray<CALayer *> *_blades; NSMutableArray<CALayer *> *_loose;
    UILabel *_title, *_sub; UIView *_rows; NSString *_which; UIStackView *_stack; void (^_tap)(NSInteger); CGSize _laid; BOOL _open;
}

- (instancetype)initWithFrame:(CGRect)f {
    if (!(self = [super initWithFrame:f])) { return nil; }
    self.backgroundColor = hex(0x0A0F1E, 1); self.clipsToBounds = YES; _loose = [NSMutableArray array];
    CAGradientLayer *sea = [CAGradientLayer layer]; _sea = sea;
    sea.colors = @[(id)hex(0x17417A, 1).CGColor, (id)hex(0x12305E, 1).CGColor, (id)hex(0x101C33, 1).CGColor, (id)hex(0x131313, 1).CGColor]; sea.locations = @[@0, @0.09, @0.26, @0.46];
    [self.layer addSublayer:sea];
    _wave = [CAShapeLayer layer]; _wave.fillColor = hex(0x17417A, 1).CGColor; _crest = [CAShapeLayer layer]; _crest.fillColor = NULL; _crest.strokeColor = hex(0xF4FBFF, 1).CGColor; _crest.lineWidth = 4.5; _crest.lineCap = kCALineCapRound;
    [sea addSublayer:_wave]; [sea addSublayer:_crest];
    _fan = [CALayer layer]; [self.layer addSublayer:_fan];
    NSMutableArray *bl = [NSMutableArray array];
    for (int i = 0; i < 5; i++) {
        CAGradientLayer *g = [CAGradientLayer layer]; g.colors = @[(id)hex(0x8CF5DF, 1).CGColor, (id)hex(0x38BDEB, 1).CGColor, (id)hex(0x4C7DFF, 1).CGColor]; g.locations = @[@0, @0.5, @1];
        g.startPoint = CGPointMake(0.5, 16.0 / 62); g.endPoint = CGPointMake(0.5, 54.0 / 62); g.anchorPoint = CGPointMake(0.5, 12.0 / 62); g.bounds = CGRectMake(0, 0, kFanW, kFanH); g.position = CGPointMake(kFanW / 2, kFanH * 12 / 62);
        CGFloat k = kFanW / 100; const CGFloat *p = kBlade[i]; UIBezierPath *b = [UIBezierPath bezierPath];
        // inner corner, outer arc (radius 40), inner arc (radius 12) around (50, 12)
        [b moveToPoint:CGPointMake(p[0] * k, p[1] * k)]; [b addLineToPoint:CGPointMake(p[2] * k, p[3] * k)];
        CGFloat a = atan2(p[3] - 12, p[2] - 50), z = atan2(p[5] - 12, p[4] - 50), c = atan2(p[7] - 12, p[6] - 50), d = atan2(p[1] - 12, p[0] - 50); CGPoint o = CGPointMake(50 * k, 12 * k);
        [b addArcWithCenter:o radius:40 * k startAngle:a endAngle:z clockwise:YES]; [b addArcWithCenter:o radius:12 * k startAngle:c endAngle:d clockwise:NO]; [b closePath];
        CAShapeLayer *m = [CAShapeLayer layer]; m.path = b.CGPath; m.lineWidth = 1.4 * k; m.lineJoin = kCALineJoinRound; m.strokeColor = UIColor.blackColor.CGColor; m.fillColor = UIColor.blackColor.CGColor; g.mask = m;
        [_fan addSublayer:g]; [bl addObject:g];
    }
    _blades = bl;
    _title = [UILabel new];  _title.adjustsFontSizeToFitWidth = YES; _title.textColor = hex(0xF1F1EF, 1); _title.textAlignment = NSTextAlignmentCenter; [self addSubview:_title];
    _sub = [UILabel new]; _sub.font = [UIFont systemFontOfSize:15.5]; _sub.textColor = hex(0xB9C6DA, 1); _sub.textAlignment = NSTextAlignmentCenter; _sub.numberOfLines = 3; [self addSubview:_sub]; _rows = [UIView new]; _which = @""; [self addSubview:_rows];
    _stack = [UIStackView new]; _stack.axis = UILayoutConstraintAxisVertical; _stack.alignment = UIStackViewAlignmentCenter; _stack.spacing = 12; [self addSubview:_stack];
    self.isAccessibilityElement = NO; self.words = [DiveWords name:nil set:nil own:nil]; [self still]; return self;
}

- (BOOL)deep { return _open; }
- (NSString *)shown { return _which; }
- (void)setWords:(DiveWords *)w {
    _words = w; _title.text = w.title; _title.font = [UIFont systemFontOfSize:[w.nameKey isEqualToString:@"ko"] ? 25 : 28 weight:UIFontWeightBold];
    if (_which.length) { NSString *k = _which; _which = @""; [self checks:k move:NO]; }
}
- (void)checks:(NSString *)which move:(BOOL)move {
    if ([which isEqualToString:_which]) { return; }
    NSString *old = _which; _which = [which copy]; _line = nil; _sub.text = nil;
    for (UIView *v in [_rows.subviews copy]) { [v removeFromSuperview]; }
    UIFont *font = [UIFont systemFontOfSize:16 weight:UIFontWeightMedium]; NSMutableArray<UILabel *> *l = [NSMutableArray array]; CGFloat wide = 0;
    // As wide as the widest line that may still come, so that the block does not shift
    NSArray<NSString *> *all = [which hasPrefix:@"a"] ? @[_words.again] : _words.lines;
    for (NSString *t in all) { UILabel *x = [UILabel new]; x.text = t; x.font = font; [l addObject:x]; wide = MAX(wide, [x sizeThatFits:CGSizeMake(400, 26)].width); }
    NSUInteger n = 0; NSString *said = nil;
    for (NSUInteger i = 0; i < which.length; i++) {
        unichar c = [which characterAtIndex:i]; NSUInteger k = c == 'a' ? 0 : (NSUInteger)(c - '0'); if (k >= all.count || !all[k].length) { continue; }
        UIView *row = [[UIView alloc] initWithFrame:CGRectMake(0, n * 26, wide + 23, 26)]; UILabel *x = l[k]; x.frame = CGRectMake(23, 0, wide, 26); x.textColor = i + 1 == which.length ? hex(0xF1F1EF, 1) : hex(0xC5D2E6, 1); [row addSubview:x];
        UIBezierPath *b = [UIBezierPath bezierPath]; [b moveToPoint:CGPointMake(3.33, 13.33)]; [b addLineToPoint:CGPointMake(6.33, 16.33)]; [b addLineToPoint:CGPointMake(12.67, 10)];
        CAShapeLayer *m = [CAShapeLayer layer]; m.path = b.CGPath; m.fillColor = NULL; m.strokeColor = hex(0x8CF5DF, 1).CGColor; m.lineWidth = 2; m.lineCap = kCALineCapRound; m.lineJoin = kCALineJoinRound; [row.layer addSublayer:m]; [_rows addSubview:row]; n++;
        if (move && i >= old.length && !UIAccessibilityIsReduceMotionEnabled()) { [self move:row.layer path:@"opacity" from:@0 to:@1 secs:0.26 after:0 curve:nil]; [self move:row.layer path:@"transform.translation.y" from:@9 to:@0 secs:0.26 after:0 curve:nil]; }
        said = all[k];
    }
    _rows.bounds = CGRectMake(0, 0, wide + 31, n * 26); [self place]; if (said) { UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification, said); }
}
- (void)setLine:(NSString *)l { _line = [l copy]; _sub.text = l; if (l.length) { _which = @""; for (UIView *v in [_rows.subviews copy]) { [v removeFromSuperview]; } } [self place]; if (l.length) { UIAccessibilityPostNotification(UIAccessibilityAnnouncementNotification, l); } }

- (void)layoutSubviews { [super layoutSubviews]; if (!CGSizeEqualToSize(_laid, self.bounds.size)) { [self place]; } }

- (void)place {
    CGFloat W = self.bounds.size.width, H = self.bounds.size.height; if (W < 1 || H < 1) { return; }
    [CATransaction begin]; [CATransaction setDisableActions:YES];
    if (!CGSizeEqualToSize(_laid, self.bounds.size)) {
        _laid = self.bounds.size; CATransform3D t = _sea.transform; _sea.transform = CATransform3DIdentity; _sea.frame = CGRectMake(0, H * kSeaAt, W, H * kSeaH); _sea.transform = t;
        // waves: 200 wide, 11 high, long enough to drift sideways
        CGFloat w = W + 800; UIBezierPath *p = [UIBezierPath bezierPath]; [p moveToPoint:CGPointMake(0, -1)];
        for (CGFloat x = 0; x < w; x += 200) { [p addQuadCurveToPoint:CGPointMake(x + 100, -1) controlPoint:CGPointMake(x + 50, -23)]; [p addQuadCurveToPoint:CGPointMake(x + 200, -1) controlPoint:CGPointMake(x + 150, 21)]; }
        _crest.path = p.CGPath; [p addLineToPoint:CGPointMake(w + 200, 25)]; [p addLineToPoint:CGPointMake(0, 25)]; [p closePath]; _wave.path = p.CGPath;
        _fan.bounds = CGRectMake(0, 0, kFanW, kFanH); _fan.position = CGPointMake(W / 2, H * kFanAt);
        if (_open) { _sea.transform = [self deepSea]; }
    }
    [CATransaction commit];
    CGFloat top = H * kFanAt + 78; _title.frame = CGRectMake(20, top, W - 40, 36); _rows.frame = CGRectMake((W - _rows.bounds.size.width) / 2, top + 45, _rows.bounds.size.width, _rows.bounds.size.height); CGFloat sw = MIN(W - 68, 420); CGSize s = [_sub sizeThatFits:CGSizeMake(sw, 200)]; _sub.frame = CGRectMake((W - sw) / 2, top + 43, sw, s.height);
    CGSize b = [_stack systemLayoutSizeFittingSize:UILayoutFittingCompressedSize]; _stack.frame = CGRectMake((W - b.width) / 2, H - 46 - b.height, b.width, b.height);
}
- (CATransform3D)deepSea { return CATransform3DMakeTranslation(0, -kDeep * kSeaH * self.bounds.size.height, 0); }

// MARK: states

- (void)clear {
    for (CALayer *l in _loose) { [l removeFromSuperlayer]; } [_loose removeAllObjects];
    for (CALayer *l in [@[_sea, _fan, _wave, _crest, _title.layer, _sub.layer, _rows.layer] arrayByAddingObjectsFromArray:_blades]) { [l removeAllAnimations]; }
}
- (void)setOpen:(BOOL)on {
    _open = on; [CATransaction begin]; [CATransaction setDisableActions:YES];
    for (int i = 0; i < 5; i++) { _blades[i].transform = on ? CATransform3DIdentity : CATransform3DMakeRotation(kFold[i] * M_PI / 180, 0, 0, 1); }
    _sea.transform = [self deepSea]; [CATransaction commit];
}
- (void)still { [self clear]; [self setOpen:YES]; }

- (NSTimeInterval)quick {
    [self still]; if (UIAccessibilityIsReduceMotionEnabled()) { return 0; }
    [self move:_fan path:@"transform" from:at(0, 0.7) to:at(0, 1) secs:0.36 after:0.06 curve:curve(0.2, 0.9, 0.3, 1.2)]; [self move:_fan path:@"opacity" from:@0 to:@1 secs:0.36 after:0.06 curve:nil];
    for (CALayer *l in @[_title.layer, _rows.layer]) { [self move:l path:@"opacity" from:@0 to:@1 secs:0.26 after:0.12 curve:nil]; }
    [self bubbles:6 after:0]; return 0.82;
}

- (NSTimeInterval)dive {
    [self layoutIfNeeded]; [self place]; [self clear]; [self setOpen:YES]; if (UIAccessibilityIsReduceMotionEnabled()) { return 0; }
    CGFloat H = self.bounds.size.height; NSTimeInterval hit = 0.66, wide = hit + 0.43;
    CABasicAnimation *drift = [CABasicAnimation animationWithKeyPath:@"transform.translation.x"]; drift.fromValue = @0; drift.toValue = @-400; drift.duration = 2.6; drift.repeatCount = 4; [_wave addAnimation:drift forKey:@"d"]; [_crest addAnimation:drift forKey:@"d"];
    // jump in from above, sink, come back up a little
    CAKeyframeAnimation *fall = [CAKeyframeAnimation animationWithKeyPath:@"transform"];
    CATransform3D up = CATransform3DScale(CATransform3DRotate(CATransform3DMakeTranslation(0, -H * 0.5, 0), -14 * M_PI / 180, 0, 0, 1), 0.8, 0.8, 1);
    NSTimeInterval all = hit + 0.9; fall.values = @[[NSValue valueWithCATransform3D:up], [NSValue valueWithCATransform3D:up], at(0, 0.86), at(46, 0.9), at(-7, 1.02), at(0, 1)];
    fall.keyTimes = @[@0, @(0.2 / all), @(hit / all), @((hit + 0.378) / all), @((hit + 0.72) / all), @1]; fall.duration = all;
    CAMediaTimingFunction *io = curve(0.42, 0, 0.58, 1); fall.timingFunctions = @[io, curve(0.55, 0, 0.9, 0.6), io, io, io]; [_fan addAnimation:fall forKey:@"f"];
    [self move:_sea path:@"transform" from:[NSValue valueWithCATransform3D:CATransform3DIdentity] to:[NSValue valueWithCATransform3D:[self deepSea]] secs:0.76 after:hit + 0.12 curve:curve(0.4, 0, 0.2, 1)];
    for (int i = 0; i < 2; i++) { [self ring:i after:hit + i * 0.11]; }
    for (int i = 0; i < 6; i++) { [self drop:i after:hit]; }
    [self bubbles:11 after:hit];
    for (int i = 0; i < 5; i++) { int n = kOrder[i]; [self move:_blades[n] path:@"transform.rotation.z" from:@(kFold[n] * M_PI / 180) to:@0 secs:0.52 after:wide + i * 0.055 curve:curve(0.2, 0.9, 0.3, 1.3)]; }
    for (UIView *v in @[_title, _sub]) { [self move:v.layer path:@"opacity" from:@0 to:@1 secs:0.36 after:wide + 0.18 curve:nil]; [self move:v.layer path:@"transform.translation.y" from:@16 to:@0 secs:0.36 after:wide + 0.18 curve:nil]; }
    return wide + 0.76;
}

- (void)fold {
    BOOL calm = UIAccessibilityIsReduceMotionEnabled(), was = _open; for (CALayer *l in _blades) { [l removeAllAnimations]; } [self setOpen:NO];
    if (was && !calm) { for (int i = 0; i < 5; i++) { [self move:_blades[i] path:@"transform.rotation.z" from:@0 to:@(kFold[i] * M_PI / 180) secs:0.42 after:0 curve:nil]; } }
}

- (void)buttons:(NSArray<NSString *> *)titles tap:(void (^)(NSInteger))tap {
    for (UIView *v in [_stack.arrangedSubviews copy]) { [v removeFromSuperview]; } _tap = [tap copy];
    [titles enumerateObjectsUsingBlock:^(NSString *t, NSUInteger i, BOOL *stop) {
        UIButtonConfiguration *c = [UIButtonConfiguration filledButtonConfiguration]; c.cornerStyle = UIButtonConfigurationCornerStyleCapsule; c.contentInsets = NSDirectionalEdgeInsetsMake(14, 24, 14, 24);
        c.baseBackgroundColor = i ? hex(0xFFFFFF, 0.1) : hex(0xEAEAE7, 1); c.baseForegroundColor = i ? hex(0xF1F1EF, 1) : hex(0x131313, 1);
        c.attributedTitle = [[NSAttributedString alloc] initWithString:t attributes:@{NSFontAttributeName: [UIFont systemFontOfSize:16.5 weight:UIFontWeightSemibold]}];
        UIButton *b = [UIButton buttonWithConfiguration:c primaryAction:nil]; b.tag = (NSInteger)i; [b addTarget:self action:@selector(tapped:) forControlEvents:UIControlEventTouchUpInside]; [self->_stack addArrangedSubview:b];
    }];
    [self place];
}
- (void)tapped:(UIButton *)b { if (_tap) { _tap(b.tag); } }

// MARK: small pieces

/// Model value is already the end; `backwards` holds the start until its turn.
- (void)move:(CALayer *)l path:(NSString *)p from:(id)a to:(id)b secs:(NSTimeInterval)s after:(NSTimeInterval)w curve:(CAMediaTimingFunction *)c {
    CABasicAnimation *x = [CABasicAnimation animationWithKeyPath:p]; x.fromValue = a; x.toValue = b; x.duration = s; x.beginTime = CACurrentMediaTime() + w; x.fillMode = kCAFillModeBackwards; x.timingFunction = c ?: curve(0.2, 0.8, 0.2, 1); [l addAnimation:x forKey:p];
}
- (void)puff:(CALayer *)l moves:(NSArray *)m times:(NSArray *)t fade:(NSArray *)f secs:(NSTimeInterval)s after:(NSTimeInterval)w {
    l.opacity = 0; [self.layer insertSublayer:l below:_fan]; [_loose addObject:l];
    CAKeyframeAnimation *a = [CAKeyframeAnimation animationWithKeyPath:@"transform"]; a.values = m; a.keyTimes = t; CAKeyframeAnimation *o = [CAKeyframeAnimation animationWithKeyPath:@"opacity"]; o.values = f; o.keyTimes = t;
    CAAnimationGroup *g = [CAAnimationGroup animation]; g.animations = @[a, o]; g.duration = s; g.beginTime = CACurrentMediaTime() + w; g.timingFunction = [CAMediaTimingFunction functionWithName:kCAMediaTimingFunctionEaseOut]; [l addAnimation:g forKey:@"p"];
}
- (CGPoint)splash { return CGPointMake(self.bounds.size.width / 2, self.bounds.size.height * kSeaAt); }
- (void)ring:(int)i after:(NSTimeInterval)w {
    CAShapeLayer *r = [CAShapeLayer layer]; r.path = [UIBezierPath bezierPathWithOvalInRect:CGRectMake(-180, -35, 360, 70)].CGPath; r.fillColor = NULL; r.strokeColor = hex(0xC8EEFF, 0.8).CGColor; r.lineWidth = 2; r.position = [self splash];
    [self puff:r moves:@[at(0, 0.08), at(0, 0.7 + i * 0.3)] times:@[@0, @1] fade:@[@0.9, @0] secs:0.7 after:w];
}
- (void)drop:(int)i after:(NSTimeInterval)w {
    CAShapeLayer *r = [CAShapeLayer layer]; r.path = [UIBezierPath bezierPathWithOvalInRect:CGRectMake(-3.5, -3.5, 7, 7)].CGPath; r.fillColor = hex(0xF4FBFF, 1).CGColor; r.position = [self splash];
    CGFloat d = (i - 2.5) * 26, h = -(30 - fabs(2.5 - i) * 14 + 60);
    NSValue *(^to)(CGFloat, CGFloat) = ^(CGFloat x, CGFloat y) { return [NSValue valueWithCATransform3D:CATransform3DMakeTranslation(x, y, 0)]; };
    [self puff:r moves:@[to(0, 0), to(d * 0.7, h), to(d, 10)] times:@[@0, @0.5, @1] fade:@[@1, @1, @0] secs:0.56 after:w];
}
- (void)bubbles:(int)n after:(NSTimeInterval)w {
    CGSize S = self.bounds.size; double (^r)(void) = ^{ return arc4random_uniform(1000) / 1000.0; };
    for (int i = 0; i < n; i++) {
        CGFloat s = 4 + r() * 10; CAShapeLayer *b = [CAShapeLayer layer]; b.path = [UIBezierPath bezierPathWithOvalInRect:CGRectMake(-s / 2, -s / 2, s, s)].CGPath; b.fillColor = NULL; b.strokeColor = hex(0xC8EEFF, 0.75).CGColor; b.lineWidth = 1.6;
        b.position = CGPointMake(S.width * (0.34 + r() * 0.32), S.height * (0.46 + r() * 0.12)); NSValue *go = [NSValue valueWithCATransform3D:CATransform3DMakeTranslation((r() - 0.5) * 50, -(130 + r() * 130), 0)], *mid = [NSValue valueWithCATransform3D:CATransform3DIdentity];
        [self puff:b moves:@[mid, mid, go] times:@[@0, @0.02, @1] fade:@[@0, @0.9, @0] secs:0.9 + r() * 0.7 after:w + r() * 0.35];
    }
}
@end
