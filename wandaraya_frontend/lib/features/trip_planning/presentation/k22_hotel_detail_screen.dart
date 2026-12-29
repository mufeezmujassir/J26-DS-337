// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K22HotelDetailScreen extends StatelessWidget {
  const K22HotelDetailScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k22",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.lg,
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, 0, 0, Space.xl),
          children: [
            TravelImage(
              "images/bridge.svg",
              height: 208,
              label: "Ella Misty Tea Cottage",
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.fromLTRB(
                Space.pageMargin,
                0,
                Space.pageMargin,
                0,
              ),
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineMd,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Misty Tea Cottage, Ella")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Ella · 1.1 km from Nine Arch trailhead",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      end: true,
                      children: [
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("LKR 14,500")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("per night (est.)")],
                        ),
                      ],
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
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.onSurface,
                      children: [TravelText("Room & Capacity")],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      style: TypeScale.bodySm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.muted,
                          children: [TravelText("Suggested setup")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [TravelText("1 Triple Cottage · 3 guests")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      style: TypeScale.bodySm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.muted,
                          children: [TravelText("2-Night total (11–13 Jan)")],
                        ),
                        TravelPanel(
                          ink: AppColors.primary,
                          weight: FontWeight.w500,
                          children: [TravelText("Est. LKR 29,000")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      style: TypeScale.bodySm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.muted,
                          children: [TravelText("Listed amenities")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [
                            TravelText("Wi-Fi, Breakfast, Valley view"),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surfaceVariant,
                  border: AppColors.border,
                  radius: Corners.md,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Informational listing only")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "WANDARAYA does not book or hold rooms.",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "preview",
                      control: 1,
                      group: 0,
                      child: TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.secondary,
                        children: [TravelText("Source")],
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
          flex: [0, 1],
          children: [
            TravelButton(
              "back",
              control: 0,
              group: 1,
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
              style: TypeScale.headlineSm,
              ink: AppColors.primary,
              heading: true,
              children: [TravelText("Stay Details")],
            ),
          ],
        ),
        TravelPanel(
          padding: EdgeInsets.fromLTRB(Space.sm, Space.xs, Space.sm, Space.xs),
          background: AppColors.softAccent,
          radius: Corners.full,
          style: TypeScale.labelMd,
          ink: AppColors.aiAccentText,
          children: [TravelText("Demo")],
        ),
      ],
    ),
    footer: TravelPanel(
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.md,
        Space.pageMargin,
        Space.md,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      children: [
        TravelButton(
          "k23",
          control: 2,
          group: 2,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            background: AppColors.primary,
            radius: Corners.md,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Select for Nights 2–3")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
