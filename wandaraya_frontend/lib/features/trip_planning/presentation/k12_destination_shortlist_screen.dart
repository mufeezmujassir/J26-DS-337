// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K12DestinationShortlistScreen extends StatelessWidget {
  const K12DestinationShortlistScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k12",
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
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [0, 2, 0],
              article: true,
              children: [
                TravelImage(
                  "images/kandy.svg",
                  width: 64,
                  height: 64,
                  label: "Kandy Lake",
                ),
                TravelPanel(
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Kandy Lake & Temple")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("Suggested by WANDARAYA · 3/3 agree"),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "remove",
                  control: 2,
                  group: 0,
                  label: "Remove Kandy",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.muted,
                    flex: [0],
                    children: [TravelIcon("delete_outline", size: 20)],
                  ),
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [0, 2, 0],
              article: true,
              children: [
                TravelImage(
                  "images/bridge.svg",
                  width: 64,
                  height: 64,
                  label: "Nine Arch Bridge Ella",
                ),
                TravelPanel(
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Nine Arch Bridge, Ella")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("Suggested by Nadeesha · 3/3 agree"),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "remove",
                  control: 3,
                  group: 1,
                  label: "Remove Ella",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.muted,
                    flex: [0],
                    children: [TravelIcon("delete_outline", size: 20)],
                  ),
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [0, 2, 0],
              article: true,
              children: [
                TravelImage(
                  "images/fort.svg",
                  width: 64,
                  height: 64,
                  label: "Galle Fort",
                ),
                TravelPanel(
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Galle Dutch Fort")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Suggested by Kasun · 3/3 agree")],
                    ),
                  ],
                ),
                TravelButton(
                  "remove",
                  control: 4,
                  group: 2,
                  label: "Remove Galle",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.muted,
                    flex: [0],
                    children: [TravelIcon("delete_outline", size: 20)],
                  ),
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [0, 2, 0],
              article: true,
              children: [
                TravelImage(
                  "images/coast.svg",
                  width: 64,
                  height: 64,
                  label: "Weligama Bay",
                ),
                TravelPanel(
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Weligama Bay Beach")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("Suggested by Dinithi · 2/3 agree"),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "remove",
                  control: 5,
                  group: 3,
                  label: "Remove Weligama",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.muted,
                    flex: [0],
                    children: [TravelIcon("delete_outline", size: 20)],
                  ),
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
                  group: 4,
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
                      children: [TravelText("Group Shortlist")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("4 places shortlisted · Not yet final"),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "c02",
              control: 1,
              group: 5,
              child: TravelPanel(
                center: true,
                middle: true,
                style: TypeScale.labelMd,
                ink: AppColors.secondary,
                children: [TravelText("+ Explore")],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      gap: Space.sm,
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
          "k13",
          control: 6,
          group: 6,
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
                children: [TravelText("Review & finalize (4 places)")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
