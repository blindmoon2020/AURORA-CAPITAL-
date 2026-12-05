import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

void main() => runApp(const AuroraCapitalApp());

class AuroraCapitalApp extends StatelessWidget {
  const AuroraCapitalApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'AURORA Capital',
      theme: ThemeData.dark().copyWith(
        primarySwatch: Colors.blue,
        scaffoldBackgroundColor: const Color(0xFF0A0E1A),
        cardTheme: CardTheme(
          color: const Color(0xFF131828),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        ),
      ),
      home: const HomePage(),
    );
  }
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  List<Map<String, dynamic>> _prices = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _fetchPrices();
  }

  Future<void> _fetchPrices() async {
    try {
      final response = await http.get(Uri.parse('http://localhost:8000/api/prices'));
      if (response.statusCode == 200) {
        setState(() {
          _prices = jsonDecode(response.body);
          _loading = false;
        });
      }
    } catch (e) {
      setState(() {
        _prices = [
          {'symbol': 'BTC', 'price': 67000, 'change': 2.5},
          {'symbol': 'ETH', 'price': 3200, 'change': 1.8},
          {'symbol': 'AAPL', 'price': 185, 'change': -0.5},
          {'symbol': 'MSFT', 'price': 380, 'change': 0.8},
          {'symbol': 'TSLA', 'price': 250, 'change': 3.2},
          {'symbol': 'GOOGL', 'price': 140, 'change': -1.2},
        ];
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('AURORA Capital',
            style: TextStyle(
              background: LinearGradient(
                colors: [Color(0xFF4F8CFF), Color(0xFF6C5CE7)],
              ).createBoxStyle(),
            )),
        backgroundColor: Colors.transparent,
        elevation: 0,
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView.builder(
              itemCount: _prices.length,
              itemBuilder: (context, index) {
                final price = _prices[index];
                return Card(
                  margin: const EdgeInsets.all(8),
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: Colors.blue.shade800,
                      child: Text(
                        price['symbol'],
                        style: const TextStyle(color: Colors.white),
                      ),
                    ),
                    title: Text(
                      '\$${(price['price'] as num).toStringAsFixed(2)}',
                      style: const TextStyle(
                          fontSize: 18, fontWeight: FontWeight.bold),
                    ),
                    subtitle: Text(
                      price['change'] >= 0
                          ? '+${price['change']}%'
                          : '${price['change']}%',
                      style: TextStyle(
                          color: price['change'] >= 0
                              ? Colors.green
                              : Colors.red,
                          fontSize: 16),
                    ),
                    trailing: Icon(
                        price['change'] >= 0
                            ? Icons.trending_up
                            : Icons.trending_down,
                        color: price['change'] >= 0
                            ? Colors.green
                            : Colors.red),
                  ),
                );
              },
            ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _showOnboarding(context),
        icon: const Icon(Icons.psychology),
        label: const Text('Onboarding'),
        backgroundColor: const Color(0xFF4F8CFF),
      ),
    );
  }

  void _showOnboarding(BuildContext context) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('🧠 Psychological Assessment'),
        content: const SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Answer questions to get personalized portfolio'),
              SizedBox(height: 10),
              Text('1. Risk tolerance'),
              Text('2. Investment horizon'),
              Text('3. Capital amount'),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Start'),
          ),
        ],
      ),
    );
  }
}