// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K13GroupDisagreementVoteScreen extends StatelessWidget {
  const K13GroupDisagreementVoteScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k13",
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
              background: AppColors.softAccent,
              border: Color(0x6619A7A0),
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
                        TravelImage(
                          "brand/logo.png",
                          width: 28,
                          height: 28,
                          label: "WANDARAYA",
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Day 3 Morning Activity")],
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
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Owner confirms")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "One member wants a scenic hike while another prefers a relaxed morning. Here is a compromise option too:",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "vote",
                      control: 1,
                      group: 0,
                      child: TravelPanel(
                        gap: Space.xs,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        children: [
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            between: true,
                            stretch: true,
                            flex: [1, 1],
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.onSurface,
                                children: [
                                  TravelText("Ella Rock Hike (3.5 hrs)"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.labelMd,
                                ink: AppColors.muted,
                                children: [TravelText("1 vote")],
                              ),
                            ],
                          ),
                          TravelPanel(
                            style: TypeScale.bodySm,
                            ink: AppColors.muted,
                            children: [
                              TravelText(
                                "Concern: Steep climb conflicts with no-hike note",
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "vote",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        gap: Space.xs,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.surface,
                        border: AppColors.primary,
                        radius: Corners.md,
                        children: [
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            between: true,
                            stretch: true,
                            flex: [1, 1],
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.primary,
                                children: [
                                  TravelText(
                                    "Compromise: Tea Estate Walk & Café",
                                  ),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.labelMd,
                                ink: AppColors.aiAccentText,
                                children: [TravelText("2 votes ✓")],
                              ),
                            ],
                          ),
                          TravelPanel(
                            style: TypeScale.bodySm,
                            ink: AppColors.onSurface,
                            children: [
                              TravelText(
                                "Gentle 40-min trail with hill views + relaxed breakfast",
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "vote",
                      control: 3,
                      group: 0,
                      child: TravelPanel(
                        gap: Space.xs,
                        padding: EdgeInsets.all(Space.md),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        children: [
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            between: true,
                            stretch: true,
                            flex: [1, 1],
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.onSurface,
                                children: [TravelText("Relaxed Town Morning")],
                              ),
                              TravelPanel(
                                style: TypeScale.labelMd,
                                ink: AppColors.muted,
                                children: [TravelText("0 votes")],
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.onSoftAccent,
                  children: [
                    TravelText(
                      "Decision rule: Group owner (Nadeesha) confirms final choice after votes.",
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
                      ink: AppColors.warningText,
                      children: [TravelText("Group vote open")],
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
              background: AppColors.surfaceVariant,
              border: AppColors.border,
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.muted,
              children: [TravelText("2/3 voted")],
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
          hint: "Discuss options with your group…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 4,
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
