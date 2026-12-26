import 'package:flutter/material.dart';

void main() {
  runApp(const WandarayaApp());
}

class WandarayaApp extends StatelessWidget {
  const WandarayaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Wandaraya',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.green),
        useMaterial3: true,
      ),
      home: const Scaffold(
        body: Center(child: Text('Wandaraya frontend workspace')),
      ),
    );
  }
}
