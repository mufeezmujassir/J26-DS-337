// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K16InlineOptimizedRouteOptionsScreen extends StatelessWidget {
  const K16InlineOptimizedRouteOptionsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k16",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.md,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          messages: true,
          children: [
            TravelPanel(
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  middle: true,
                  stretch: true,
                  minHeight: 128,
                  background: AppColors.softAccent,
                  flex: [2, 0],
                  children: [
                    TravelImage("images/k16.svg", height: 180),
                    TravelPanel(
                      overlay: Alignment.topRight,
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("~520 km · 5 days")],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.md,
                    Space.sm,
                    Space.md,
                    Space.sm,
                  ),
                  border: AppColors.border,
                  side: "t",
                  flex: [1],
                  children: [
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText("Colombo → Kandy → Ella → Weligama → Galle"),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.softAccent,
              border: AppColors.aiAccent,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Balanced (Train + Van)")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: Color(0x4d19A7A0),
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Recommended")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.onSoftAccent,
                  children: [
                    TravelText(
                      "Scenic Kandy–Ella train + private van for coastal legs. ~11.5 hrs total transit · Est. LKR 34,000 transport.",
                    ),
                  ],
                ),
                TravelButton(
                  "k18",
                  control: 2,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    background: AppColors.primary,
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onPrimary,
                    children: [TravelText("Select balanced route")],
                  ),
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.onSurface,
                      heading: true,
                      children: [TravelText("Fastest (Private Van)")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("~9.5 hrs")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Door-to-door van across all 5 days; skips the scenic train ride. Est. LKR 48,000 transport.",
                    ),
                  ],
                ),
                TravelButton(
                  "k18",
                  control: 3,
                  group: 1,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.primary,
                    children: [TravelText("Select fastest")],
                  ),
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.onSurface,
                      heading: true,
                      children: [TravelText("Lowest Cost (Train + Bus)")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("~14 hrs")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Public rail & expressway bus. Est. LKR 12,500 transport; more transfers.",
                    ),
                  ],
                ),
                TravelButton(
                  "k18",
                  control: 4,
                  group: 2,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.md,
                    style: TypeScale.labelMd,
                    ink: AppColors.primary,
                    children: [TravelText("Select lowest cost")],
                  ),
                ),
              ],
            ),
          ],
        ),
      ],
    ),
    header: TravelPanel(
      stretch: true,
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          between: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.sm,
            Space.pageMargin,
            Space.sm,
          ),
          flex: [2, 0],
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 2],
              children: [
                TravelButton(
                  "k01",
                  control: 0,
                  group: 3,
                  label: "Back to Chats",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.onSurface,
                    flex: [0],
                    children: [TravelIcon("arrow_back", size: 22)],
                  ),
                ),
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Route Options")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Compare & select · Demo")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "c08",
              control: 1,
              group: 4,
              child: TravelPanel(
                center: true,
                middle: true,
                style: TypeScale.labelMd,
                ink: AppColors.secondary,
                children: [TravelText("Full map")],
              ),
            ),
          ],
        ),
        TravelPanel(
          rail: true,
          gap: Space.xs,
          center: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.xs,
            Space.pageMargin,
            Space.xs,
          ),
          background: AppColors.surfaceVariant,
          border: AppColors.border,
          side: "t",
          children: [
            TravelButton(
              "k11",
              control: -1,
              group: 5,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                background: AppColors.successContainer,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.successText,
                children: [TravelText("2. Places ✓")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k16",
              control: -1,
              group: 5,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                background: Color(0x1a073B66),
                border: Color(0x33073B66),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.primary,
                children: [TravelText("3. Route")],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      horizontal: true,
      gap: Space.sm,
      center: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      flex: [2, 0],
      children: [
        TravelField(
          kind: "text",
          hint: "Ask about route tradeoffs…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 5,
          group: 6,
          label: "Send message",
          selected: true,
          child: TravelPanel(
            horizontal: true,
            center: true,
            middle: true,
            width: Space.touchTarget,
            minHeight: Space.touchTarget,
            background: AppColors.primary,
            radius: Corners.full,
            ink: AppColors.onPrimary,
            flex: [0],
            children: [TravelIcon("send", size: 20)],
          ),
        ),
      ],
    ),
  );
}
