// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H20DuplicateTripScreen extends StatelessWidget {
  const H20DuplicateTripScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h20",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.lg,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          children: [
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.muted,
                  children: [TravelText("Copying from completed plan")],
                ),
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Southern Coast Surf & Fort")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.onSurfaceVariant,
                  children: [TravelText("Weligama · Galle · Mirissa · 4 Days")],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.lg,
              stretch: true,
              children: [
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      stretch: true,
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("New Trip Title")],
                    ),
                    TravelField(
                      kind: "text",
                      hint: "",
                      initial: "Southern Coast Surf & Fort (Feb)",
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelPanel(
                          stretch: true,
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Start Date")],
                        ),
                        TravelField(
                          kind: "text",
                          hint: "",
                          initial: "14 Feb 2026",
                        ),
                      ],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      children: [
                        TravelPanel(
                          stretch: true,
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Travelers")],
                        ),
                        TravelField(
                          kind: "text",
                          hint: "",
                          initial: "4 Friends",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.softAccent,
                  border: AppColors.aiAccent,
                  radius: Corners.lg,
                  flex: [0, 1],
                  children: [
                    TravelIcon("sync", size: 20, color: AppColors.aiAccentText),
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("Automatic Revalidation")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSoftAccent,
                          children: [
                            TravelText(
                              "WANDARAYA will re-check February weather, Poya holidays, and opening hours for your new dates before opening the draft in chat.",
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
      ],
    ),
    header: TravelPanel(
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
      side: "b",
      flex: [0, 1],
      children: [
        TravelButton(
          "back",
          control: 0,
          group: 0,
          label: "Back to Trip History",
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
          children: [TravelText("Duplicate Trip")],
        ),
      ],
    ),
    footer: TravelPanel(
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
          "k08",
          control: 1,
          group: 1,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
            background: AppColors.primary,
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Create & revalidate draft")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
