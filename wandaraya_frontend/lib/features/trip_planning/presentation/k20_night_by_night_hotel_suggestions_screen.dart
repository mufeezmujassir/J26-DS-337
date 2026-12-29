// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class K20NightByNightHotelSuggestionsScreen extends StatelessWidget {
  const K20NightByNightHotelSuggestionsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "k20",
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
            TravelButton(
              "k22",
              control: -1,
              group: 1,
              child: TravelPanel(
                stretch: true,
                background: AppColors.surface,
                border: AppColors.aiAccent,
                radius: Corners.lg,
                shadow: true,
                article: true,
                children: [
                  TravelImage(
                    "images/kandy.svg",
                    height: 144,
                    label: "Kandy Hills Veranda Guesthouse",
                  ),
                  TravelPanel(
                    gap: Space.sm,
                    stretch: true,
                    padding: EdgeInsets.all(Space.lg),
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        between: true,
                        stretch: true,
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.primary,
                                heading: true,
                                children: [
                                  TravelText("Kandy Hills Veranda (Demo)"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText(
                                    "1.4 km to Temple · 1 Triple Room",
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
                            ink: AppColors.primary,
                            children: [TravelText("LKR 13,500")],
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [
                          TravelText(
                            "Indicative estimate · Availability unverified",
                          ),
                        ],
                      ),
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        stretch: true,
                        padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                        flex: [2, 0],
                        children: [
                          TravelButton(
                            "k23",
                            control: 2,
                            group: 0,
                            selected: true,
                            child: TravelPanel(
                              center: true,
                              middle: true,
                              stretch: true,
                              minHeight: Space.touchTarget,
                              background: AppColors.primary,
                              radius: Corners.md,
                              style: TypeScale.labelMd,
                              ink: AppColors.onPrimary,
                              children: [TravelText("Select stay")],
                            ),
                          ),
                          TravelButton(
                            "k21",
                            control: 3,
                            group: 0,
                            child: TravelPanel(
                              center: true,
                              middle: true,
                              minHeight: Space.touchTarget,
                              padding: EdgeInsets.fromLTRB(
                                Space.md,
                                0,
                                Space.md,
                                0,
                              ),
                              background: AppColors.surface,
                              border: AppColors.border,
                              radius: Corners.md,
                              style: TypeScale.labelMd,
                              ink: AppColors.primary,
                              children: [TravelText("Compare")],
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ],
              ),
            ),
            TravelButton(
              "k22",
              control: -1,
              group: 1,
              child: TravelPanel(
                stretch: true,
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.lg,
                shadow: true,
                article: true,
                children: [
                  TravelImage(
                    "images/bridge.svg",
                    height: 144,
                    label: "Tea Valley Homestay",
                  ),
                  TravelPanel(
                    gap: Space.sm,
                    stretch: true,
                    padding: EdgeInsets.all(Space.lg),
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        between: true,
                        stretch: true,
                        flex: [1, 1],
                        children: [
                          TravelPanel(
                            children: [
                              TravelPanel(
                                style: TypeScale.headlineSm,
                                ink: AppColors.onSurface,
                                heading: true,
                                children: [
                                  TravelText("Lakeview Homestay (Demo)"),
                                ],
                              ),
                              TravelPanel(
                                style: TypeScale.bodySm,
                                ink: AppColors.muted,
                                children: [
                                  TravelText("0.8 km to Lake · 1 Family Suite"),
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
                            ink: AppColors.onSurface,
                            children: [TravelText("LKR 16,000")],
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.bodySm,
                        ink: AppColors.muted,
                        children: [
                          TravelText("Indicative estimate · External source"),
                        ],
                      ),
                      TravelPanel(
                        horizontal: true,
                        gap: Space.sm,
                        center: true,
                        stretch: true,
                        padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                        flex: [2, 0],
                        children: [
                          TravelButton(
                            "k23",
                            control: 4,
                            group: 2,
                            selected: true,
                            child: TravelPanel(
                              center: true,
                              middle: true,
                              stretch: true,
                              minHeight: Space.touchTarget,
                              background: AppColors.softAccent,
                              border: Color(0x6619A7A0),
                              radius: Corners.md,
                              style: TypeScale.labelMd,
                              ink: AppColors.primary,
                              children: [TravelText("Select stay")],
                            ),
                          ),
                          TravelButton(
                            "k21",
                            control: 5,
                            group: 2,
                            child: TravelPanel(
                              center: true,
                              middle: true,
                              minHeight: Space.touchTarget,
                              padding: EdgeInsets.fromLTRB(
                                Space.md,
                                0,
                                Space.md,
                                0,
                              ),
                              background: AppColors.surface,
                              border: AppColors.border,
                              radius: Corners.md,
                              style: TypeScale.labelMd,
                              ink: AppColors.primary,
                              children: [TravelText("Compare")],
                            ),
                          ),
                        ],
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
                  group: 3,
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
                      children: [TravelText("Night 1 of 4 · Kandy")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("Check-in 10 Jan · 3 guests · Demo"),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelButton(
              "k23",
              control: 1,
              group: 4,
              child: TravelPanel(
                center: true,
                middle: true,
                style: TypeScale.labelMd,
                ink: AppColors.secondary,
                children: [TravelText("Own stay")],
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
          hint: "Ask about rooms or budget…",
          initial: "",
          composer: true,
        ),
        TravelButton(
          "send",
          control: 6,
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
