// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H08LanguageSettingsScreen extends StatelessWidget {
  const H08LanguageSettingsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h08",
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
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("App Language")],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.onSurface,
                      children: [TravelText("English")],
                    ),
                    TravelField(
                      kind: "radio",
                      hint: "",
                      initial: "",
                      checked: true,
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  padding: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      style: TypeScale.sinhalaBody,
                      ink: AppColors.onSurface,
                      children: [TravelText("සිංහල (Sinhala)")],
                    ),
                    TravelField(kind: "radio", hint: "", initial: ""),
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
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  minHeight: Space.touchTarget,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [
                            TravelText("Auto-detect Singlish & Sinhala"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Understand mixed-language chat messages",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelField(
                      kind: "checkbox",
                      hint: "",
                      initial: "",
                      checked: true,
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.softAccent,
              border: Color(0x6619A7A0),
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.onSoftAccent,
                  children: [TravelText("Live Chat Preview")],
                ),
                TravelPanel(
                  style: TypeScale.sinhalaBody,
                  ink: AppColors.onSoftAccent,
                  children: [
                    TravelText(
                      "\"Ella trip eka 10–14 Jan දාගමු\" → Understood: Ella trip, 10–14 Jan",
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
          children: [TravelText("Language Settings")],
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
          "h05",
          control: 1,
          group: 1,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.primary,
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Save language settings")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
