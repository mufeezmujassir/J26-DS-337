// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class L09UnauthorizedOrRevokedLinkScreen extends StatelessWidget {
  const L09UnauthorizedOrRevokedLinkScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "l09",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          horizontal: true,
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
          flex: [1],
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 1],
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 32,
                  height: 28,
                  label: "WANDARAYA logo",
                ),
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("WANDARAYA")],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          gap: Space.lg,
          center: true,
          middle: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.xxl,
            Space.pageMargin,
            Space.xxl,
          ),
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              middle: true,
              width: 64,
              minHeight: 64,
              background: AppColors.surfaceVariant,
              border: AppColors.border,
              radius: Corners.full,
              ink: AppColors.primary,
              flex: [0],
              children: [TravelIcon("link_off", size: 32)],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineMd,
                  ink: AppColors.primary,
                  heading: true,
                  children: [
                    TravelText("This shared plan is no longer available"),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurfaceVariant,
                  children: [
                    TravelText(
                      "The owner may have unpublished this itinerary or revoked the share link. Private trip details are not shown.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.fromLTRB(0, Space.md, 0, 0),
              children: [
                TravelButton(
                  "l01",
                  control: 0,
                  group: 0,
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
                        children: [
                          TravelText("Explore public Sri Lanka plans"),
                        ],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "preview",
                  control: 1,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.primary,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Request access from owner")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          center: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          children: [
            TravelPanel(
              style: TypeScale.bodySm,
              ink: AppColors.muted,
              children: [TravelText("Explore Sri Lanka. Intelligently.")],
            ),
          ],
        ),
      ],
    ),
  );
}
