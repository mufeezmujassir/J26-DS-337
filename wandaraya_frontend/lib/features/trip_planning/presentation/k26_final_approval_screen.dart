// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K26FinalApprovalScreen extends StatelessWidget {
  const K26FinalApprovalScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k26",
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
              children: [
                TravelPanel(
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  children: [TravelText("Group Readiness Checklist")],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  style: TypeScale.bodySm,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Unresolved decisions")],
                        ),
                        TravelPanel(
                          ink: AppColors.successText,
                          weight: FontWeight.w500,
                          children: [TravelText("0 remaining")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Nadeesha (Group Owner)")],
                        ),
                        TravelPanel(
                          ink: AppColors.successText,
                          weight: FontWeight.w500,
                          children: [TravelText("Approved ✓")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Kasun (Editor)")],
                        ),
                        TravelPanel(
                          ink: AppColors.successText,
                          weight: FontWeight.w500,
                          children: [TravelText("Approved ✓")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.onSurface,
                          children: [TravelText("Dinithi (Member)")],
                        ),
                        TravelPanel(
                          ink: AppColors.successText,
                          weight: FontWeight.w500,
                          children: [TravelText("Approved ✓")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.softAccent,
                  border: Color(0x4d19A7A0),
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelText(
                          "Confirming saves version 1.0 to Trips and enables optional trip monitoring for weather & route alerts.",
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
                  children: [TravelText("Final Approval")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("Confirm & save to Trips")],
                ),
              ],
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
          "k27",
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
                children: [TravelText("Confirm trip & save to Trips")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
