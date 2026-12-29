// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class L08ReportSharedPlanScreen extends StatelessWidget {
  const L08ReportSharedPlanScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "l08",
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
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.muted,
                  children: [TravelText("Reporting itinerary")],
                ),
                TravelPanel(
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  children: [TravelText("Ella & Galle 4-Day Express")],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Select a Reason")],
                ),
                TravelPanel(
                  stretch: true,
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      center: true,
                      stretch: true,
                      minHeight: Space.touchTarget,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [0, 1],
                      children: [
                        TravelField(
                          kind: "radio",
                          hint: "",
                          initial: "",
                          checked: true,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Unsafe or restricted route advice"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      center: true,
                      stretch: true,
                      minHeight: Space.touchTarget,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [0, 1],
                      children: [
                        TravelField(kind: "radio", hint: "", initial: ""),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Outdated or misleading prices/hours"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      center: true,
                      stretch: true,
                      minHeight: Space.touchTarget,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [0, 1],
                      children: [
                        TravelField(kind: "radio", hint: "", initial: ""),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Spam or promotional solicitation"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      center: true,
                      stretch: true,
                      minHeight: Space.touchTarget,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [0, 1],
                      children: [
                        TravelField(kind: "radio", hint: "", initial: ""),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Private or personal info exposed"),
                          ],
                        ),
                      ],
                    ),
                  ],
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
                  children: [TravelText("Additional Details (Optional)")],
                ),
                TravelField(
                  kind: "textarea",
                  hint: "Share helpful context for moderators...",
                  initial: "",
                ),
              ],
            ),
            TravelPanel(
              style: TypeScale.bodySm,
              ink: AppColors.muted,
              children: [
                TravelText(
                  "Your identity is kept private and is never shared with the plan creator.",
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
          label: "Close report form",
          child: TravelPanel(
            horizontal: true,
            center: true,
            middle: true,
            width: Space.touchTarget,
            minHeight: Space.touchTarget,
            radius: Corners.full,
            ink: AppColors.onSurface,
            flex: [0],
            children: [TravelIcon("close", size: 22)],
          ),
        ),
        TravelPanel(
          style: TypeScale.headlineSm,
          ink: AppColors.primary,
          heading: true,
          children: [TravelText("Report Shared Plan")],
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
          "preview",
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
                children: [TravelText("Submit confidential report")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
