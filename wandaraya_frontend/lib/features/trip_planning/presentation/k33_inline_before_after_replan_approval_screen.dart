// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K33InlineBeforeAfterReplanApprovalScreen extends StatelessWidget {
  const K33InlineBeforeAfterReplanApprovalScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k33",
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
              border: AppColors.border,
              radius: Corners.lg,
              shadow: true,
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
                      style: TypeScale.headlineSm,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Before & After (Day 3)")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("LKR 114,300 est.")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: Color(0x7fFFEDEB),
                  border: Color(0x4dE85D5D),
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.errorText,
                      children: [TravelText("Before (v1.0)")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "02:00 PM · Nine Arch Bridge & Outdoor Tea Walk",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: Color(0x99DCFCE7),
                  border: Color(0x6622C55E),
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.successText,
                      children: [TravelText("After (v1.1 Proposed)")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "02:00 PM · Halpewatte Tea Factory & Tasting (Covered)",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.background,
                  border: AppColors.border,
                  radius: Corners.md,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.muted,
                      children: [TravelText("Group approvals")],
                    ),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [
                        TravelText("2 / 3 approved (Nadeesha pending)"),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "k34",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Accept v1.1")],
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
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: Color(0x66E85D5D),
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.errorText,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Reject change")],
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
                      children: [TravelText("Approve Replan (v1.1)")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.warningText,
                      children: [
                        TravelText("v1.0 stays active until approved"),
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
              background: AppColors.warningContainer,
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.warningText,
              children: [TravelText("Pending")],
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
          hint: "Comment on this change…",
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
