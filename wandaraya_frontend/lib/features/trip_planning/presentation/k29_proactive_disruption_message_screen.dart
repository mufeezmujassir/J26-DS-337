// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K29ProactiveDisruptionMessageScreen extends StatelessWidget {
  const K29ProactiveDisruptionMessageScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k29",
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
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: Color(0x66E85D5D),
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelPanel(
                          horizontal: true,
                          center: true,
                          middle: true,
                          width: 40,
                          minHeight: 40,
                          background: AppColors.errorContainer,
                          radius: Corners.full,
                          ink: AppColors.errorText,
                          flex: [0],
                          children: [TravelIcon("thunderstorm", size: 22)],
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.primary,
                              heading: true,
                              children: [
                                TravelText("Day 3 Weather Alert: Ella"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [
                                TravelText("12 Jan · 02:00 PM – 05:30 PM"),
                              ],
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(
                        Space.sm,
                        Space.xs,
                        Space.sm,
                        Space.xs,
                      ),
                      background: AppColors.errorContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.errorText,
                      children: [TravelText("Moderate")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    Text.rich(
                      TextSpan(
                        children: [
                          TextSpan(
                            text: " Heavy afternoon rain is forecast in Ella on Day 3. Your outdoor walk at ",
                          ),
                          TextSpan(
                            text: "Nine Arch Bridge & Tea Trail",
                            style: TextStyle(
                              fontWeight: FontWeight.w600,
                              color: AppColors.primary,
                            ),
                          ),
                          TextSpan(
                            text: " may be slippery and have low visibility. ",
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.background,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Affected stop")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Day 3 · Ella Tea Walk")],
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
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Source")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Met Dept Forecast (Demo)")],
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
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Unaffected")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.successText,
                          children: [
                            TravelText("Days 1, 2 & 4 stay unchanged"),
                          ],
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
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelText("Quick question before replanning"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelText(
                          "Would you like an indoor tea & spice alternative in Ella for Day 3 afternoon, or shift the bridge walk to Day 3 morning?",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "k30",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.xs,
                        center: true,
                        middle: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelLg,
                        ink: AppColors.onPrimary,
                        flex: [0, 1],
                        children: [
                          TravelIcon("auto_awesome", size: 18),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            children: [
                              TravelText("Suggest indoor alternatives"),
                            ],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "k28",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        stretch: true,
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
                            children: [TravelText("Keep original plan anyway")],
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
                  group: 1,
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
                      ink: AppColors.errorText,
                      children: [TravelText("Change proposed · Day 3 alert")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              padding: EdgeInsets.fromLTRB(
                Space.sm,
                Space.xs,
                Space.sm,
                Space.xs,
              ),
              background: AppColors.warningContainer,
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.warningText,
              children: [TravelText("Demo")],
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
          hint: "Reply in English, Sinhala, or Singlish…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 3,
          group: 2,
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
