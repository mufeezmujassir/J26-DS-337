// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H02TripDetailExplorerScreen extends StatelessWidget {
  const H02TripDetailExplorerScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h02",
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
                      children: [TravelText("Est. total")],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("LKR 114,300")],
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
                      children: [TravelText("Travelers")],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("3 Friends")],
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
              article: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Confirmed Stays & Route")],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText("Night 1: Kandy Hills Veranda (Kandy)"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText("Nights 2–3: Misty Tea Cottage (Ella)"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText("Night 4: Friend's Villa (Weligama)"),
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
      side: "b",
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          between: true,
          stretch: true,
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
                  label: "Back to My Trips",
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
                      ink: AppColors.successText,
                      children: [TravelText("10–14 Jan · Plan v1.1")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "l04",
              control: 1,
              group: 1,
              label: "Share trip",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                radius: Corners.full,
                ink: AppColors.primary,
                flex: [0],
                children: [TravelIcon("share", size: 20)],
              ),
            ),
          ],
        ),
        TravelPanel(
          columns: 5,
          gap: Space.xs,
          stretch: true,
          padding: EdgeInsets.all(Space.xs),
          background: AppColors.background,
          border: AppColors.border,
          radius: Corners.md,
          children: [
            TravelButton(
              "pick",
              control: 2,
              group: 2,
              selected: true,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                background: AppColors.primary,
                radius: Corners.sm,
                style: TypeScale.labelSm,
                ink: AppColors.onPrimary,
                children: [
                  TravelPanel(
                    style: TypeScale.labelSm,
                    children: [TravelText("Overview")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "pick",
              control: 3,
              group: 2,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                radius: Corners.sm,
                style: TypeScale.labelSm,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelSm,
                    children: [TravelText("Days")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "c08",
              control: 4,
              group: 2,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                radius: Corners.sm,
                style: TypeScale.labelSm,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelSm,
                    children: [TravelText("Map")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "pick",
              control: 5,
              group: 2,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                radius: Corners.sm,
                style: TypeScale.labelSm,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelSm,
                    children: [TravelText("Budget")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "pick",
              control: 6,
              group: 2,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(Space.xs, 0, Space.xs, 0),
                radius: Corners.sm,
                style: TypeScale.labelSm,
                ink: AppColors.onSurface,
                children: [
                  TravelPanel(
                    style: TypeScale.labelSm,
                    children: [TravelText("Group")],
                  ),
                ],
              ),
            ),
          ],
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
          "h19",
          control: 7,
          group: 3,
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
                children: [TravelText("Places checklist")],
              ),
            ],
          ),
        ),
        TravelButton(
          "k08",
          control: 8,
          group: 3,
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
                children: [TravelText("Edit in chat")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
