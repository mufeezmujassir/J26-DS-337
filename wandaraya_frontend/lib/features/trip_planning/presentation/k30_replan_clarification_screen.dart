// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K30ReplanClarificationScreen extends StatelessWidget {
  const K30ReplanClarificationScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k30",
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
                  ink: AppColors.muted,
                  children: [TravelText("Kasun · 09:44 AM")],
                ),
                TravelPanel(
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.lg,
                    Space.md,
                    Space.lg,
                    Space.md,
                  ),
                  background: AppColors.primary,
                  radius: Corners.lg,
                  ink: AppColors.onPrimary,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      children: [
                        TravelText(
                          "Ella walk eka afternoon eke cancel karala indoor tea factory ekakata yamu. Budget eka LKR 120,000 athule thiyaganna.",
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
                  ink: AppColors.muted,
                  children: [TravelText("Dinithi · 09:45 AM")],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.lg,
                    Space.md,
                    Space.lg,
                    Space.md,
                  ),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      style: TypeScale.sinhalaBody,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "ඔව්, Misty Tea Cottage එකයි Day 1 Kandy නවාතැනයි වෙනස් කරන්න එපා.",
                        ),
                      ],
                    ),
                    TravelPanel(
                      padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                      border: AppColors.border,
                      side: "t",
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Translated: Yes, don't change Misty Tea Cottage or Day 1 Kandy stay.",
                        ),
                      ],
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
              border: Color(0x6619A7A0),
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  stretch: true,
                  flex: [0, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      middle: true,
                      width: 32,
                      minHeight: 32,
                      padding: EdgeInsets.all(Space.xs),
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      flex: [2],
                      children: [
                        TravelImage("brand/logo.png", label: "WANDARAYA"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineSm,
                      ink: AppColors.onSoftAccent,
                      heading: true,
                      children: [TravelText("Replan Constraints Locked")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "lock",
                          size: 18,
                          color: AppColors.aiAccentText,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSoftAccent,
                          children: [
                            TravelText("Keep Day 1 Kandy & Misty Tea Cottage"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "umbrella",
                          size: 18,
                          color: AppColors.aiAccentText,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSoftAccent,
                          children: [
                            TravelText("Replace Day 3 afternoon outdoor walk"),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "payments",
                          size: 18,
                          color: AppColors.aiAccentText,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSoftAccent,
                          children: [
                            TravelText("Stay within LKR 120,000 total budget"),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "k31",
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
                      TravelIcon("search", size: 18),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Find indoor replacements")],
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
                      children: [TravelText("Change proposed · Clarifying")],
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
              background: AppColors.softAccent,
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.onSoftAccent,
              children: [TravelText("3 members")],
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
          hint: "Add another constraint…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 2,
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
