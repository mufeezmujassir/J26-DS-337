// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class L02SharedItineraryDetailScreen extends StatelessWidget {
  const L02SharedItineraryDetailScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "l02",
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
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Published by Nadeesha P.")],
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
                      children: [TravelText("Updated Today")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.headlineMd,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Hill Country & Southern Coast")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "5 days · 8 stops · Est. LKR 114,300 (Demo). Using this plan creates an independent draft in your chat and revalidates your dates.",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.md, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      stretch: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "looks_one",
                          size: 18,
                          color: AppColors.secondary,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText(
                              "Day 1: Colombo → Kandy (Temple of the Tooth)",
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
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "looks_two",
                          size: 18,
                          color: AppColors.secondary,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText(
                              "Days 2–3: Ella (Nine Arch & Tea Factory)",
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
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "looks_3",
                          size: 18,
                          color: AppColors.secondary,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Days 4–5: Weligama Bay & Galle Fort"),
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
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      flex: [2, 0],
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          flex: [0, 2],
          children: [
            TravelButton(
              "back",
              control: 0,
              group: 0,
              label: "Back",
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
                  children: [TravelText("Shared Plan Preview")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("Sanitized · No private chat")],
                ),
              ],
            ),
          ],
        ),
        TravelButton(
          "l08",
          control: 1,
          group: 1,
          label: "Report shared plan",
          child: TravelPanel(
            horizontal: true,
            center: true,
            middle: true,
            width: Space.touchTarget,
            minHeight: Space.touchTarget,
            radius: Corners.full,
            ink: AppColors.muted,
            flex: [0],
            children: [TravelIcon("flag", size: 20)],
          ),
        ),
      ],
    ),
    footer: TravelPanel(
      columns: 2,
      gap: Space.sm,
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
      children: [
        TravelButton(
          "toggle",
          control: 2,
          group: 2,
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
              TravelIcon("bookmark_border", size: 18),
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("Save plan")],
              ),
            ],
          ),
        ),
        TravelButton(
          "j15",
          control: 3,
          group: 2,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.primary,
            radius: Corners.md,
            style: TypeScale.labelMd,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("Use this plan")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
