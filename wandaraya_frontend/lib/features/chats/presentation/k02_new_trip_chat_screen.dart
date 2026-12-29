// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K02NewTripChatScreen extends StatelessWidget {
  const K02NewTripChatScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k02",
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
          gap: Space.xl,
          stretch: true,
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              flex: [0, 1, 0],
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
                  style: TypeScale.headlineMd,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("New trip chat")],
                ),
                TravelPanel(width: Space.touchTarget, children: []),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.onSurface,
                  children: [TravelText("Conversation type")],
                ),
                TravelPanel(
                  columns: 2,
                  gap: Space.md,
                  stretch: true,
                  children: [
                    TravelButton(
                      "pick",
                      control: 1,
                      group: 1,
                      child: TravelPanel(
                        gap: Space.sm,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.all(Space.lg),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.lg,
                        children: [
                          TravelIcon(
                            "person",
                            size: 24,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            stretch: true,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.onSurface,
                                children: [TravelText("Solo trip")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [TravelText("Just you & AI")],
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "pick",
                      control: 2,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        gap: Space.sm,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.all(Space.lg),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.lg,
                        children: [
                          TravelPanel(
                            horizontal: true,
                            center: true,
                            between: true,
                            stretch: true,
                            flex: [0, 0],
                            children: [
                              TravelIcon(
                                "groups",
                                size: 24,
                                color: AppColors.primary,
                              ),
                              TravelIcon(
                                "check_circle",
                                size: 20,
                                color: AppColors.aiAccentText,
                                filled: true,
                              ),
                            ],
                          ),
                          TravelPanel(
                            stretch: true,
                            children: [
                              TravelPanel(
                                style: TypeScale.labelLg,
                                ink: AppColors.primary,
                                children: [TravelText("Group trip")],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.onSoftAccent,
                                children: [TravelText("Invite travelers")],
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.lg,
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
                      children: [TravelText("Chat name")],
                    ),
                    TravelField(
                      kind: "text",
                      hint: "",
                      initial: "Hill Country & Southern Coast",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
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
                          ink: AppColors.onSurface,
                          children: [TravelText("Invite link or code")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Ready to share")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      stretch: true,
                      padding: EdgeInsets.all(Space.md),
                      background: AppColors.background,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [2, 0],
                      children: [
                        TravelPanel(
                          stretch: true,
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("WND-842-SL")],
                        ),
                        TravelButton(
                          "preview",
                          control: 3,
                          group: 2,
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
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.secondary,
                            children: [TravelText("Copy link")],
                          ),
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "No long form required—just open the chat and start talking. Call @WANDARAYA whenever you’re ready to plan.",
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
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "k03",
              control: 4,
              group: 3,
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
                    children: [TravelText("Open trip chat")],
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
