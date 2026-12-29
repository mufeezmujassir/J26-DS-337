// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K24LodgingRouteBudgetRevalidationScreen extends StatelessWidget {
  const K24LodgingRouteBudgetRevalidationScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k24",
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
              background: AppColors.softAccent,
              border: Color(0x6619A7A0),
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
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
                      children: [TravelText("Revalidation Complete (Demo)")],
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
                      center: true,
                      between: true,
                      stretch: true,
                      style: TypeScale.bodySm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.muted,
                          children: [TravelText("Transport (Train + Van)")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [TravelText("LKR 34,000")],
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
                          children: [
                            TravelText("Lodging (3 paid nights + 1 own)"),
                          ],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [TravelText("LKR 42,500")],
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
                          children: [TravelText("Food & Activities (est.)")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [TravelText("LKR 36,000")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                      border: AppColors.border,
                      side: "t",
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Estimated Total")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.successText,
                          heading: true,
                          children: [TravelText("LKR 112,500")],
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
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  flex: [0, 1],
                  children: [
                    TravelIcon(
                      "schedule",
                      size: 20,
                      color: AppColors.successText,
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "Check-in/out times add +15 mins transit in Kandy; all day windows remain feasible.",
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
      flex: [2],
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
              group: 0,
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
                  children: [TravelText("Route & Budget Check")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.successText,
                  children: [TravelText("Feasible within LKR 120,000")],
                ),
              ],
            ),
          ],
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
          "k25",
          control: 1,
          group: 1,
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
                children: [TravelText("Assemble full itinerary")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
