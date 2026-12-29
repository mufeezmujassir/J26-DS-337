// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K07ConflictingInformationScreen extends StatelessWidget {
  const K07ConflictingInformationScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k07",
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
              border: AppColors.warning,
              radius: Corners.lg,
              article: true,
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
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "warning",
                          size: 22,
                          color: AppColors.warningText,
                        ),
                        TravelPanel(
                          style: TypeScale.headlineSm,
                          ink: AppColors.onSurface,
                          heading: true,
                          children: [TravelText("Resolve budget conflict")],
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
                      children: [TravelText("Unresolved")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Two different budget interpretations appeared in your group chat. Which one should WANDARAYA use?",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "k08",
                      control: 2,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        between: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.md,
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.primary,
                                children: [
                                  TravelText("LKR 120,000 total (group)"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.onSoftAccent,
                                children: [
                                  TravelText(
                                    "Hard limit · ≈ LKR 40,000 per person",
                                  ),
                                ],
                              ),
                            ],
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.aiAccentText,
                            children: [TravelText("Use this")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "k08",
                      control: 3,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        between: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.background,
                        border: AppColors.border,
                        radius: Corners.md,
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.onSurface,
                                children: [
                                  TravelText("LKR 120,000 per person"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText("Flexible · ≈ LKR 360,000 total"),
                                ],
                              ),
                            ],
                          ),
                          TravelPanel(
                            style: TypeScale.labelMd,
                            ink: AppColors.secondary,
                            children: [TravelText("Select")],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [TravelText("Constraint: Hard limit")],
                    ),
                    TravelButton(
                      "k08",
                      control: 4,
                      group: 1,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        padding: EdgeInsets.fromLTRB(0, Space.xs, 0, Space.xs),
                        style: TypeScale.labelMd,
                        ink: AppColors.muted,
                        children: [TravelText("Skip for now")],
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
                      ink: AppColors.warningText,
                      children: [TravelText("Needs group confirmation")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "k37",
              control: 1,
              group: 3,
              label: "Chat options",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                radius: Corners.full,
                ink: AppColors.onSurface,
                flex: [0],
                children: [TravelIcon("more_vert", size: 20)],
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
          hint: "Reply to group or clarify…",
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
