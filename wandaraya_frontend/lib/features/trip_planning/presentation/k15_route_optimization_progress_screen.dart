// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K15RouteOptimizationProgressScreen extends StatelessWidget {
  const K15RouteOptimizationProgressScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k15",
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
              horizontal: true,
              gap: Space.sm,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [2, 0],
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  flex: [0, 1],
                  children: [
                    TravelIcon("lock", size: 20, color: AppColors.primary),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "4 confirmed stops · Colombo start · 5 days",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.secondary,
                  children: [TravelText("Locked")],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.softAccent,
              border: Color(0x6619A7A0),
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
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelImage(
                          "brand/logo.png",
                          width: 32,
                          height: 32,
                          label: "WANDARAYA",
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Optimizing your route")],
                        ),
                      ],
                    ),
                    TravelButton(
                      "k14",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [TravelText("Cancel")],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "check_circle",
                          size: 18,
                          color: AppColors.successText,
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText(
                              "Sequenced Kandy → Ella → Galle → Weligama",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "progress_activity",
                          size: 18,
                          color: AppColors.secondary,
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.primary,
                          children: [
                            TravelText(
                              "Checking Kandy–Ella scenic train & road times…",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      ink: AppColors.muted,
                      flex: [0, 1],
                      children: [
                        TravelIcon("radio_button_unchecked", size: 18),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          children: [
                            TravelText("Comparing LKR 120,000 budget options"),
                          ],
                        ),
                      ],
                    ),
                  ],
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
                  group: 1,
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
                      children: [TravelText("Hill Country & Coast")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Optimizing your route…")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "k37",
              control: 1,
              group: 2,
              label: "Chat options",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                radius: Corners.full,
                ink: AppColors.onSurface,
                flex: [0],
                children: [TravelIcon("more_vert", size: 20)],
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
              group: 3,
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
              group: 3,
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
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k20",
              control: -1,
              group: 3,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.muted,
                children: [TravelText("4. Stays")],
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
          hint: "Chat stays open while optimizing…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 3,
          group: 4,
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
