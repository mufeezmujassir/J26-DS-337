import 'package:flutter/material.dart';

class WandarayaApp extends StatelessWidget {
  const WandarayaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'WANDARAYA',
      debugShowCheckedModeBanner: false,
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
