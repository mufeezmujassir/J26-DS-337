// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H13HelpCenterScreen extends StatelessWidget {
  const H13HelpCenterScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h13",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xl,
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
              center: true,
              stretch: true,
              padding: EdgeInsets.symmetric(horizontal: 12),
              gap: 8,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.md,
              flex: [0, 2],
              children: [
                TravelIcon("search", size: 20, color: AppColors.muted),
                TravelField(
                  kind: "search",
                  hint: "Search FAQs (e.g., Poya days, group votes)",
                  initial: "",
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Common Questions")],
                ),
                TravelPanel(
                  stretch: true,
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    Material(
                      color: AppColors.surface,
                      child: ExpansionTile(
                        title: TravelPanel(
                          horizontal: true,
                          center: true,
                          between: true,
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [
                                TravelText(
                                  "How does WANDARAYA handle Sinhala & Singlish?",
                                ),
                              ],
                            ),
                            TravelIcon(
                              "expand_more",
                              size: 20,
                              color: AppColors.muted,
                            ),
                          ],
                        ),
                        children: [
                          TravelPanel(
                            padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                            style: TypeScale.bodyMd,
                            ink: AppColors.onSurfaceVariant,
                            children: [
                              TravelText(
                                "You can write naturally in English, Sinhala script, or Singlish inside any solo or group chat. WANDARAYA preserves the original message and offers inline translations when needed.",
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    Material(
                      color: AppColors.surface,
                      child: ExpansionTile(
                        title: TravelPanel(
                          horizontal: true,
                          center: true,
                          between: true,
                          flex: [1, 0],
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [
                                TravelText(
                                  "Are hotel or train tickets booked automatically?",
                                ),
                              ],
                            ),
                            TravelIcon(
                              "expand_more",
                              size: 20,
                              color: AppColors.muted,
                            ),
                          ],
                        ),
                        children: [
                          TravelPanel(
                            padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                            style: TypeScale.bodyMd,
                            ink: AppColors.onSurfaceVariant,
                            children: [
                              TravelText(
                                "No. WANDARAYA builds verified route, stay, and budget plans for you to review and confirm—no tickets or payments are processed automatically.",
                              ),
                            ],
                          ),
                        ],
                      ),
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
              children: [
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Report Incorrect Place Info")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Spot outdated opening hours, entrance fees, or road closures? Let our curation team know.",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelField(
                  kind: "textarea",
                  hint: "Example: Ravana Falls viewpoint trail closed for maintenance...",
                  initial: "",
                ),
                TravelButton(
                  "preview",
                  control: 1,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
                    background: AppColors.primary,
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onPrimary,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Send report to team")],
                      ),
                    ],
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
          group: 1,
          label: "Back to Profile",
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
          children: [TravelText("Help Center")],
        ),
      ],
    ),
  );
}
