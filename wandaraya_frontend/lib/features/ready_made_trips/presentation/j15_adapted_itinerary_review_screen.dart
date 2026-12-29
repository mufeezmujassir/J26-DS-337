// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class J15AdaptedItineraryReviewScreen extends StatelessWidget {
  const J15AdaptedItineraryReviewScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "j15",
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
              columns: 2,
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Personalized cost")],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("LKR 108,000")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Budget fit")],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.successText,
                      heading: true,
                      children: [TravelText("Within 120k")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("What changed from template")],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: Color(0x99DCFCE7),
                  border: Color(0x6622C55E),
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.successText,
                      children: [TravelText("Retained · Locked")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "Kandy Temple & Ella Nine Arch Bridge kept for 10–12 Jan.",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.softAccent,
                  border: Color(0x6619A7A0),
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("Adjusted · Day 4")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelText(
                          "Swapped Mirissa whale boat for Weligama afternoon surf to reduce early-morning transit.",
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
      flex: [1, 1],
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
                  children: [TravelText("Adapted Plan Review")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.aiAccentText,
                  children: [TravelText("Tuned to your dates & budget")],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          padding: EdgeInsets.fromLTRB(Space.sm, Space.xs, Space.sm, Space.xs),
          background: AppColors.softAccent,
          radius: Corners.full,
          style: TypeScale.labelMd,
          ink: AppColors.onSoftAccent,
          children: [TravelText("Demo")],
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
          "k12",
          control: 1,
          group: 1,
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
            children: [
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("Edit stops")],
              ),
            ],
          ),
        ),
        TravelButton(
          "k25",
          control: 2,
          group: 1,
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
                children: [TravelText("Accept to chat")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
