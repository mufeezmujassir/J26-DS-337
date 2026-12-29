// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K04MixedLanguageConversationScreen extends StatelessWidget {
  const K04MixedLanguageConversationScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k04",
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
          messages: true,
          children: [
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.secondary,
                  children: [TravelText("Dinithi · සිංහල")],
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
                      style: TypeScale.sinhalaBody,
                      ink: AppColors.onSurface,
                      children: [TravelText("අපිට ටිකක් relax වෙන්න ඕන.")],
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                      border: AppColors.border,
                      side: "t",
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText("Translated: “We want to relax a bit.”"),
                          ],
                        ),
                        TravelPanel(
                          horizontal: true,
                          gap: Space.md,
                          center: true,
                          stretch: true,
                          flex: [1, 1],
                          children: [
                            TravelButton(
                              "original",
                              control: 2,
                              group: 0,
                              child: TravelPanel(
                                center: true,
                                middle: true,
                                style: TypeScale.labelMd,
                                ink: AppColors.secondary,
                                children: [TravelText("Hide original")],
                              ),
                            ),
                            TravelButton(
                              "edit",
                              control: 3,
                              group: 0,
                              child: TravelPanel(
                                center: true,
                                middle: true,
                                style: TypeScale.labelMd,
                                ink: AppColors.muted,
                                children: [TravelText("Correct meaning")],
                              ),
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
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.secondary,
                  children: [TravelText("Kasun · Singlish")],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.warning,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "“Colombo indan train eke yamu, habai budget eka 120k total wage.”",
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.warningContainer,
                      radius: Corners.sm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.warningText,
                          children: [
                            TravelText(
                              "Uncertain: “120k total” vs per person?",
                            ),
                          ],
                        ),
                        TravelButton(
                          "k06",
                          control: 4,
                          group: 1,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            style: TypeScale.labelMd,
                            ink: AppColors.primary,
                            children: [TravelText("Clarify")],
                          ),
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
                  padding: EdgeInsets.fromLTRB(
                    Space.md,
                    Space.sm,
                    Space.md,
                    Space.sm,
                  ),
                  background: AppColors.primary,
                  radius: Corners.lg,
                  ink: AppColors.onPrimary,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      children: [TravelText("@WANDARAYA plan our trip")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("You · 10:18 AM")],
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
                  group: 2,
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
                      children: [TravelText("Hill Country & Coast")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("3 members · Auto-translate ON")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "h08",
              control: 1,
              group: 3,
              label: "Translation settings",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                radius: Corners.full,
                ink: AppColors.secondary,
                flex: [0],
                children: [TravelIcon("translate", size: 20)],
              ),
            ),
          ],
        ),
        TravelPanel(
          rail: true,
          gap: Space.xs,
          center: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.xs,
            Space.pageMargin,
            Space.xs,
          ),
          background: AppColors.surfaceVariant,
          border: AppColors.border,
          side: "t",
          children: [
            TravelButton(
              "k08",
              control: -1,
              group: 4,
              selected: true,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                background: AppColors.primary,
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.onPrimary,
                children: [TravelText("1. Brief")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k11",
              control: -1,
              group: 4,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.muted,
                children: [TravelText("2. Places")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k16",
              control: -1,
              group: 4,
              child: TravelPanel(
                padding: EdgeInsets.fromLTRB(
                  Space.sm,
                  Space.xs,
                  Space.sm,
                  Space.xs,
                ),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.muted,
                children: [TravelText("3. Route")],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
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
      side: "t",
      flex: [2, 0],
      children: [
        TravelField(
          kind: "text",
          hint: "Type in English, සිංහල, or Singlish…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 5,
          group: 5,
          label: "Send message",
          selected: true,
          child: TravelPanel(
            horizontal: true,
            center: true,
            middle: true,
            width: Space.touchTarget,
            minHeight: Space.touchTarget,
            background: AppColors.primary,
            radius: Corners.full,
            ink: AppColors.onPrimary,
            flex: [0],
            children: [TravelIcon("send", size: 20)],
          ),
        ),
      ],
    ),
  );
}
