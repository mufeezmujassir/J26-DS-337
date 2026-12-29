// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class L04PublishTripScreen extends StatelessWidget {
  const L04PublishTripScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "l04",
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
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Choose Visibility")],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.softAccent,
                      border: AppColors.aiAccent,
                      radius: Corners.lg,
                      flex: [0, 1],
                      children: [
                        TravelField(
                          kind: "radio",
                          hint: "",
                          initial: "",
                          checked: true,
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSoftAccent,
                              children: [TravelText("Link only (Unlisted)")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.onSoftAccent,
                              children: [
                                TravelText(
                                  "Anyone with the link can view and clone the itinerary.",
                                ),
                              ],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      stretch: true,
                      padding: EdgeInsets.all(Space.lg),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.lg,
                      flex: [0, 1],
                      children: [
                        TravelField(kind: "radio", hint: "", initial: ""),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [
                                TravelText("Public Community Discovery"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText(
                                  "Appears in Shared Plans for other Sri Lanka travelers.",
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
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Privacy & Sanitized Preview")],
                    ),
                    TravelIcon(
                      "verified_user",
                      size: 20,
                      color: AppColors.successText,
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.successText,
                      children: [
                        TravelText(
                          "✓ Included: Route stops, day rhythm, and estimated LKR budget.",
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSurfaceVariant,
                      children: [
                        TravelText(
                          "✕ Removed: Private group chat messages, mood signals, and member emails.",
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [0, 1],
              children: [
                TravelField(
                  kind: "checkbox",
                  hint: "",
                  initial: "",
                  checked: true,
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "I confirm all 3 trip members agreed to share this sanitized itinerary.",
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
          label: "Back to Trip Detail",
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
              children: [TravelText("Publish Trip")],
            ),
            TravelPanel(
              style: TypeScale.bodySm,
              ink: AppColors.muted,
              children: [TravelText("Hill Country & Coast")],
            ),
          ],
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
          "l05",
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
                children: [TravelText("Publish sanitized plan")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
