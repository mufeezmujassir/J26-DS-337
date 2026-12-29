// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K23StaySelectionSummaryScreen extends StatelessWidget {
  const K23StaySelectionSummaryScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k23",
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
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [1, 1],
              article: true,
              children: [
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.secondary,
                      children: [TravelText("Night 1 · 10 Jan · Kandy")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.onSurface,
                      children: [TravelText("Kandy Hills Veranda (Demo)")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Est. LKR 13,500")],
                    ),
                  ],
                ),
                TravelButton(
                  "k20",
                  control: 1,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    style: TypeScale.labelMd,
                    ink: AppColors.secondary,
                    children: [TravelText("Change")],
                  ),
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
              background: AppColors.softAccent,
              border: Color(0x6619A7A0),
              radius: Corners.lg,
              flex: [1, 1],
              article: true,
              children: [
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.aiAccentText,
                      children: [
                        TravelText("Nights 2–3 · 11–12 Jan · Ella (Reused)"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      children: [TravelText("Misty Tea Cottage (Demo)")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("Est. LKR 29,000 (2 nights)")],
                    ),
                  ],
                ),
                TravelButton(
                  "k20",
                  control: 2,
                  group: 1,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    style: TypeScale.labelMd,
                    ink: AppColors.primary,
                    children: [TravelText("Change")],
                  ),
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
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [1, 1],
              article: true,
              children: [
                TravelPanel(
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.secondary,
                      children: [TravelText("Night 4 · 13 Jan · Galle Coast")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.onSurface,
                      children: [TravelText("Own stay (Friend's villa)")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("LKR 0 · Skipped hotel suggestions"),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "k20",
                  control: 3,
                  group: 2,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    style: TypeScale.labelMd,
                    ink: AppColors.secondary,
                    children: [TravelText("Edit")],
                  ),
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
                  children: [TravelText("Stay Summary")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.successText,
                  children: [TravelText("All 4 nights covered")],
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
          ink: AppColors.primary,
          children: [TravelText("LKR 42,500")],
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
          "k24",
          control: 4,
          group: 4,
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
                children: [TravelText("Confirm stays & revalidate")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
