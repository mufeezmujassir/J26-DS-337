// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K21AccommodationComparisonScreen extends StatelessWidget {
  const K21AccommodationComparisonScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k21",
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
              horizontal: true,
              gap: Space.sm,
              center: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.warningContainer,
              radius: Corners.md,
              flex: [0, 1],
              children: [
                TravelIcon("info", size: 20, color: AppColors.warningText),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.warningText,
                  children: [
                    TravelText(
                      "Availability unknown unless verified on external listing.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  columns: 2,
                  stretch: true,
                  border: AppColors.border,
                  side: "b",
                  children: [
                    TravelPanel(
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.softAccent,
                      border: AppColors.border,
                      side: "r",
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Kandy Hills Veranda")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("Est. LKR 13,500")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Lakeview Homestay")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Est. LKR 16,000")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  stretch: true,
                  style: TypeScale.bodySm,
                  children: [
                    TravelPanel(
                      columns: 2,
                      stretch: true,
                      children: [
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          border: AppColors.border,
                          side: "r",
                          children: [
                            TravelPanel(
                              ink: AppColors.muted,
                              children: [TravelText("Distance")],
                            ),
                            TravelPanel(
                              ink: AppColors.onSurface,
                              weight: FontWeight.w500,
                              children: [TravelText("1.4 km to center")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          children: [
                            TravelPanel(
                              ink: AppColors.muted,
                              children: [TravelText("Distance")],
                            ),
                            TravelPanel(
                              ink: AppColors.onSurface,
                              weight: FontWeight.w500,
                              children: [TravelText("0.8 km to center")],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      columns: 2,
                      stretch: true,
                      children: [
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          border: AppColors.border,
                          side: "r",
                          children: [
                            TravelPanel(
                              ink: AppColors.muted,
                              children: [TravelText("Room setup")],
                            ),
                            TravelPanel(
                              ink: AppColors.onSurface,
                              weight: FontWeight.w500,
                              children: [TravelText("1 Triple (3 guests)")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          children: [
                            TravelPanel(
                              ink: AppColors.muted,
                              children: [TravelText("Room setup")],
                            ),
                            TravelPanel(
                              ink: AppColors.onSurface,
                              weight: FontWeight.w500,
                              children: [TravelText("1 Family Suite")],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      columns: 2,
                      stretch: true,
                      children: [
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          border: AppColors.border,
                          side: "r",
                          children: [
                            TravelPanel(
                              ink: AppColors.muted,
                              children: [TravelText("Check-in / out")],
                            ),
                            TravelPanel(
                              ink: AppColors.onSurface,
                              weight: FontWeight.w500,
                              children: [TravelText("2 PM / 11 AM")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          stretch: true,
                          padding: EdgeInsets.all(Space.md),
                          children: [
                            TravelPanel(
                              ink: AppColors.muted,
                              children: [TravelText("Check-in / out")],
                            ),
                            TravelPanel(
                              ink: AppColors.onSurface,
                              weight: FontWeight.w500,
                              children: [TravelText("1 PM / 10 AM")],
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surfaceVariant,
                  border: AppColors.border,
                  side: "t",
                  children: [
                    TravelButton(
                      "k23",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [TravelText("Select this")],
                      ),
                    ),
                    TravelButton(
                      "k23",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.primary,
                        children: [TravelText("Select this")],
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
      flex: [2],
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
              group: 1,
              label: "Close comparison",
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
                  children: [TravelText("Compare Night 1 Stays")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("10–11 Jan · Kandy · Demo")],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
