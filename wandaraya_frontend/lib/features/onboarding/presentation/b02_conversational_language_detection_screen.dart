// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B02ConversationalLanguageDetectionScreen extends StatelessWidget {
  const B02ConversationalLanguageDetectionScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b02",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.lg,
        Space.pageMargin,
        Space.lg,
      ),
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.lg,
          stretch: true,
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              flex: [0, 2, 0],
              children: [
                TravelButton(
                  "back",
                  control: 0,
                  group: 0,
                  label: "Go back",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.full,
                    ink: AppColors.onSurface,
                    flex: [0],
                    children: [TravelIcon("arrow_back", size: 22)],
                  ),
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("Step 2 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Language")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      stretch: true,
                      minHeight: 6,
                      background: AppColors.border,
                      radius: Corners.full,
                      children: [
                        TravelPanel(
                          fraction: 0.18,
                          minHeight: 6,
                          background: AppColors.aiAccent,
                          radius: Corners.full,
                          children: [],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "c01",
                  control: 1,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
                    style: TypeScale.labelMd,
                    ink: AppColors.muted,
                    children: [TravelText("Skip")],
                  ),
                ),
              ],
            ),
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Tell us in your own words")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Mix English, සිංහල, or Singlish—check and edit how WANDARAYA understands your note.",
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
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Your message")],
                    ),
                    TravelField(
                      kind: "textarea",
                      hint: "",
                      initial: "අපි 3 දෙනෙක් Colombo ඉඳන් Ella සහ south coast යන්න හිතන් ඉන්නේ. 5 days, LKR 120,000 wage.",
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.softAccent,
                      border: Color(0x4d19A7A0),
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.aiAccentText,
                      children: [
                        TravelText("Detected: Mixed Sinhala + English"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Original preserved")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.softAccent,
              border: Color(0x4d19A7A0),
              radius: Corners.lg,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelImage(
                          "brand/logo.png",
                          width: 24,
                          height: 24,
                          label: "WANDARAYA",
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Normalized interpretation")],
                        ),
                      ],
                    ),
                    TravelButton(
                      "edit",
                      control: 2,
                      group: 1,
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
                TravelPanel(
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "“Group of 3 travelers starting from Colombo, interested in Ella and the southern coast for 5 days with a budget around LKR 120,000.”",
                    ),
                  ],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("3 travelers")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Colombo start")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("5 days")],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.md,
                        Space.xs,
                        Space.md,
                        Space.xs,
                      ),
                      background: AppColors.warningContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.warningText,
                      children: [TravelText("LKR 120,000 (Total?)")],
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "b03",
              control: 3,
              group: 2,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                stretch: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(
                  Space.xl,
                  Space.md,
                  Space.xl,
                  Space.md,
                ),
                background: AppColors.primary,
                radius: Corners.md,
                ink: AppColors.onPrimary,
                flex: [1],
                children: [
                  TravelPanel(
                    style: TypeScale.labelLg,
                    children: [TravelText("Confirm & continue")],
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    ),
  );
}
