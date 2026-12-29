// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K25CompleteItineraryCardInChatScreen extends StatelessWidget {
  const K25CompleteItineraryCardInChatScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k25",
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
              border: AppColors.primary,
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Complete Itinerary · Demo")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineMd,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("Hill Country & Southern Coast"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "10–14 Jan · 3 travelers · Est. LKR 112,500",
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.md, 0, Space.md),
                  border: AppColors.border,
                  side: "t",
                  style: TypeScale.bodySm,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.primary,
                          weight: FontWeight.w500,
                          children: [TravelText("Day 1:")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Colombo → Kandy Lake & Temple"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.primary,
                          weight: FontWeight.w500,
                          children: [TravelText("Day 2:")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Kandy → Ella Scenic Train")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.primary,
                          weight: FontWeight.w500,
                          children: [TravelText("Day 3:")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Nine Arch Bridge & Tea Walk")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.primary,
                          weight: FontWeight.w500,
                          children: [TravelText("Day 4:")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Ella → Weligama Bay Sunset")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.primary,
                          weight: FontWeight.w500,
                          children: [TravelText("Day 5:")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Galle Dutch Fort → Colombo")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  flex: [2, 0],
                  children: [
                    TravelButton(
                      "k26",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [TravelText("Review & finalize")],
                      ),
                    ),
                    TravelButton(
                      "k08",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        children: [TravelText("Edit")],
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
                      children: [TravelText("Ready for review")],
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
              ink: AppColors.primary,
              children: [TravelText("v1 Draft")],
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
              "k20",
              control: -1,
              group: 2,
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
                children: [TravelText("4. Stays ✓")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k25",
              control: -1,
              group: 2,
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
                children: [TravelText("5. Review")],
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
          hint: "Request a change to any day…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 3,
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
