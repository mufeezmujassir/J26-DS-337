// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class I01AdminLoginScreen extends StatelessWidget {
  const I01AdminLoginScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "i01",
    body: TravelPanel(
      viewport: true,
      horizontal: true,
      center: true,
      middle: true,
      stretch: true,
      padding: EdgeInsets.all(Space.xl),
      background: AppColors.background,
      flex: [2],
      children: [
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          padding: EdgeInsets.all(Space.xxl),
          background: AppColors.surface,
          border: AppColors.border,
          radius: Corners.xl,
          shadow: true,
          children: [
            TravelPanel(
              gap: Space.sm,
              center: true,
              stretch: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  middle: true,
                  width: 64,
                  minHeight: 64,
                  padding: EdgeInsets.all(Space.sm),
                  background: AppColors.softAccent,
                  border: AppColors.border,
                  radius: Corners.full,
                  flex: [2],
                  children: [TravelImage("brand/logo.png", label: "WANDARAYA")],
                ),
                TravelPanel(
                  padding: EdgeInsets.fromLTRB(
                    Space.md,
                    Space.xs,
                    Space.md,
                    Space.xs,
                  ),
                  background: AppColors.softAccent,
                  radius: Corners.full,
                  style: TypeScale.labelMd,
                  ink: AppColors.onSoftAccent,
                  children: [TravelText("Restricted · Role-Based Access")],
                ),
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("WANDARAYA Research & Admin Console")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Authorized researchers and system administrators only. Public registration is disabled.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      stretch: true,
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Work email")],
                    ),
                    TravelField(
                      kind: "email",
                      hint: "researcher@wandaraya.lk",
                      initial: "",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      stretch: true,
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Password")],
                    ),
                    TravelField(
                      kind: "password",
                      hint: "Enter your password",
                      initial: "",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      stretch: true,
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Console role")],
                    ),
                    TravelSelect([
                      "Principal Researcher (Evaluation & Audit)",
                      "Data & Ingestion Administrator",
                    ]),
                  ],
                ),
                TravelButton(
                  "i02",
                  control: 0,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.xl, 0, Space.xl, 0),
                    margin: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                    background: AppColors.primary,
                    radius: Corners.md,
                    style: TypeScale.labelLg,
                    ink: AppColors.onPrimary,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelLg,
                        children: [TravelText("Sign in to console")],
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
  );
}
