// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K28ChatMonitoringCardScreen extends StatelessWidget {
  const K28ChatMonitoringCardScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k28",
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
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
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
                        TravelPanel(
                          horizontal: true,
                          center: true,
                          middle: true,
                          width: 40,
                          minHeight: 40,
                          padding: EdgeInsets.all(Space.xs),
                          background: AppColors.softAccent,
                          border: Color(0x4d19A7A0),
                          radius: Corners.full,
                          flex: [2],
                          children: [
                            TravelImage("brand/logo.png", label: "WANDARAYA"),
                          ],
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [TravelText("Trip Monitoring Active")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("Watching 10–14 Jan itinerary"),
                              ],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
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
                      children: [TravelText("Active")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "WANDARAYA checks weather, road advisories, and Poya or attraction closures for your confirmed stops and alerts this chat only if a change affects your plan.",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.background,
                  border: AppColors.border,
                  radius: Corners.md,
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
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Last checked")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Today, 09:40 AM")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Next check")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Today, 03:40 PM")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      wrap: true,
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                      border: AppColors.border,
                      side: "t",
                      children: [
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.softAccent,
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("Met Dept Weather")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.softAccent,
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("RDA Road Alerts")],
                        ),
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.softAccent,
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("Site Hours")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Status options")],
                    ),
                    TravelPanel(
                      columns: 3,
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelButton(
                          "pick",
                          control: 1,
                          group: 0,
                          selected: true,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.sm,
                              0,
                              Space.sm,
                              0,
                            ),
                            background: AppColors.softAccent,
                            border: AppColors.aiAccent,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelMd,
                                children: [TravelText("Active")],
                              ),
                            ],
                          ),
                        ),
                        TravelButton(
                          "pick",
                          control: 2,
                          group: 0,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.sm,
                              0,
                              Space.sm,
                              0,
                            ),
                            background: AppColors.surface,
                            border: AppColors.border,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.primary,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelMd,
                                children: [TravelText("Paused")],
                              ),
                            ],
                          ),
                        ),
                        TravelButton(
                          "pick",
                          control: 3,
                          group: 0,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.sm,
                              0,
                              Space.sm,
                              0,
                            ),
                            background: AppColors.surface,
                            border: AppColors.border,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.muted,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelMd,
                                children: [TravelText("Stale demo")],
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  children: [
                    TravelButton(
                      "k29",
                      control: 4,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        flex: [0, 1],
                        children: [
                          TravelIcon("refresh", size: 18),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Check now")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "h09",
                      control: 5,
                      group: 1,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        flex: [0, 1],
                        children: [
                          TravelIcon("tune", size: 18),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Alert settings")],
                          ),
                        ],
                      ),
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
                  group: 2,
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
                      children: [TravelText("Monitoring trip · v1.0")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              padding: EdgeInsets.fromLTRB(
                Space.sm,
                Space.xs,
                Space.sm,
                Space.xs,
              ),
              background: AppColors.softAccent,
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.onSoftAccent,
              children: [TravelText("Demo")],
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
          hint: "Ask WANDARAYA about weather or roads…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 6,
          group: 3,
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
