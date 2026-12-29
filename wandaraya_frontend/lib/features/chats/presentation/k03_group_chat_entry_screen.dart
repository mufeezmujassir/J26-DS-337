// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K03GroupChatEntryScreen extends StatelessWidget {
  const K03GroupChatEntryScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k03",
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
              center: true,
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
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Nadeesha created the group · Kasun & Dinithi joined",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.softAccent,
              border: Color(0x4d19A7A0),
              radius: Corners.lg,
              flex: [0, 1],
              article: true,
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 32,
                  height: 32,
                  label: "WANDARAYA",
                ),
                TravelPanel(
                  gap: Space.xs,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("WANDARAYA Assistant")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        Text.rich(
                          TextSpan(
                            children: [
                              TextSpan(
                                text: " Welcome! Chat naturally in your own language. Type ",
                              ),
                              TextSpan(
                                text: "@WANDARAYA",
                                style: TextStyle(
                                  fontWeight: FontWeight.w600,
                                  color: AppColors.primary,
                                ),
                              ),
                              TextSpan(text: " or tap "),
                              TextSpan(
                                text: "Plan trip",
                                style: TextStyle(
                                  fontWeight: FontWeight.w600,
                                  color: AppColors.primary,
                                ),
                              ),
                              TextSpan(
                                text: " when you want me to suggest places. ",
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
                      children: [
                        TravelText("Let's go to Ella and the south coast!"),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("You · 10:12 AM")],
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
                  children: [TravelText("Kasun")],
                ),
                TravelPanel(
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(
                    Space.md,
                    Space.sm,
                    Space.md,
                    Space.sm,
                  ),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  ink: AppColors.onSurface,
                  children: [
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      children: [
                        TravelText(
                          "I prefer scenic train rides but no long hikes.",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("10:14 AM")],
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
                      ink: AppColors.muted,
                      children: [TravelText("3 members · Draft")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.xs,
              center: true,
              flex: [0, 0],
              children: [
                TravelButton(
                  "k08",
                  control: 1,
                  group: 1,
                  label: "Pinned plan",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    radius: Corners.full,
                    ink: AppColors.secondary,
                    flex: [0],
                    children: [TravelIcon("push_pin", size: 20)],
                  ),
                ),
                TravelButton(
                  "k37",
                  control: 2,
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
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k16",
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
                children: [TravelText("3. Route")],
              ),
            ),
            TravelIcon("chevron_right", size: 14, color: AppColors.muted),
            TravelButton(
              "k20",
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
                children: [TravelText("4. Stays")],
              ),
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      gap: Space.xs,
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
        TravelPanel(
          horizontal: true,
          gap: Space.xs,
          center: true,
          stretch: true,
          flex: [1, 1],
          children: [
            TravelButton(
              "k05",
              control: 3,
              group: 3,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(
                  Space.md,
                  Space.xs,
                  Space.md,
                  Space.xs,
                ),
                background: AppColors.softAccent,
                border: Color(0x6619A7A0),
                radius: Corners.full,
                style: TypeScale.labelMd,
                ink: AppColors.primary,
                flex: [0, 1],
                children: [
                  TravelIcon(
                    "auto_awesome",
                    size: 16,
                    color: AppColors.aiAccentText,
                  ),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("Plan trip")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "mention",
              control: 4,
              group: 3,
              child: TravelPanel(
                center: true,
                middle: true,
                minHeight: Space.touchTarget,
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
                ink: AppColors.secondary,
                children: [TravelText("@WANDARAYA")],
              ),
            ),
          ],
        ),
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          stretch: true,
          flex: [2, 0],
          children: [
            TravelField(
              kind: "text",
              hint: "Message group or @WANDARAYA…",
              initial: "",
              composer: true,
            ),
            TravelButton(
              "send",
              control: 5,
              group: 4,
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
      ],
    ),
  );
}
