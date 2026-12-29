// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K05AgentTriggerAcknowledgementScreen extends StatelessWidget {
  const K05AgentTriggerAcknowledgementScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k05",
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
                  children: [TravelText("Triggered by Nadeesha · 10:18 AM")],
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
                          width: 32,
                          height: 32,
                          label: "WANDARAYA",
                        ),
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.primary,
                              children: [TravelText("WANDARAYA Assistant")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.aiAccentText,
                              children: [
                                TravelText("Triggered via @WANDARAYA"),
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
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Draft")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText("I’ve gathered what your group shared so far:"),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      style: TypeScale.bodySm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.muted,
                          children: [TravelText("Travelers")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [TravelText("3 members")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      style: TypeScale.bodySm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.muted,
                          children: [TravelText("Areas mentioned")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [TravelText("Ella, South Coast")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      style: TypeScale.bodySm,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          ink: AppColors.muted,
                          children: [TravelText("Preferences")],
                        ),
                        TravelPanel(
                          ink: AppColors.onSurface,
                          weight: FontWeight.w500,
                          children: [
                            TravelText("Relaxed, scenic train, no long hikes"),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.onSoftAccent,
                  children: [
                    TravelText(
                      "I just need your travel dates and starting city before suggesting places.",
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
                  group: 0,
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
                      ink: AppColors.aiAccentText,
                      children: [TravelText("Waiting for details")],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "k37",
              control: 1,
              group: 1,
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
              group: 2,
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
              group: 2,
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
          hint: "Reply to group…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 2,
          group: 3,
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
