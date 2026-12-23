import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api.dart';

class AuthScreen extends ConsumerStatefulWidget {
  const AuthScreen({super.key});
  @override
  ConsumerState<AuthScreen> createState() => _AuthState();
}

class _AuthState extends ConsumerState<AuthScreen> {
  final form = GlobalKey<FormState>();
  final email = TextEditingController(),
      password = TextEditingController(),
      name = TextEditingController();
  bool register = false, busy = false;
  String? error;
  @override
  void dispose() {
    email.dispose();
    password.dispose();
    name.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final api = ref.read(apiProvider);
      if (register) {
        await api.post('/auth/register', {
          'name': name.text.trim(),
          'email': email.text.trim(),
          'password': password.text,
        });
      }
      final user = await api.login(email.text.trim(), password.text);
      ref.read(sessionProvider.notifier).state = user;
    } catch (e) {
      setState(() => error = message(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        body: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Form(
                key: form,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Icon(
                      Icons.auto_awesome,
                      size: 56,
                      color: Colors.deepPurpleAccent,
                    ),
                    const SizedBox(height: 20),
                    Text(
                      'UniSphere AI',
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const Text('Your campus. Connected.'),
                    if (demoMode) ...[
                      const SizedBox(height: 16),
                      const Card(child: Padding(
                        padding: EdgeInsets.all(12),
                        child: Text('Interactive standalone demo • campus data and study previews work directly on this device.'),
                      )),
                      const SizedBox(height: 8),
                      Wrap(spacing: 8, runSpacing: 8, children: [
                        for (final role in ['student', 'faculty', 'admin'])
                          FilledButton.tonal(
                            onPressed: busy ? null : () async {
                              setState(() => busy = true);
                              try {
                                final user = await ref.read(apiProvider).login('$role@demo.local', 'demo1234');
                                ref.read(sessionProvider.notifier).state = user;
                              } catch (e) {
                                if (mounted) setState(() => error = message(e));
                              } finally {
                                if (mounted) setState(() => busy = false);
                              }
                            },
                            child: Text('Explore as $role'),
                          ),
                      ]),
                    ],
                    const SizedBox(height: 32),
                    if (register) ...[
                      TextFormField(
                        controller: name,
                        decoration: const InputDecoration(labelText: 'Name'),
                        validator: (v) =>
                            v!.trim().isEmpty ? 'Enter your name' : null,
                      ),
                      const SizedBox(height: 16),
                    ],
                    TextFormField(
                      controller: email,
                      decoration: const InputDecoration(labelText: 'Email'),
                      keyboardType: TextInputType.emailAddress,
                      validator: (v) =>
                          v!.contains('@') ? null : 'Enter a valid email',
                    ),
                    const SizedBox(height: 16),
                    TextFormField(
                      controller: password,
                      obscureText: true,
                      decoration: const InputDecoration(labelText: 'Password'),
                      validator: (v) =>
                          v!.length >= 6 ? null : 'Use at least 6 characters',
                    ),
                    if (error != null)
                      Padding(
                        padding: const EdgeInsets.all(12),
                        child: Text(
                          error!,
                          style: const TextStyle(color: Colors.redAccent),
                        ),
                      ),
                    const SizedBox(height: 24),
                    FilledButton(
                      onPressed: busy ? null : submit,
                      child: Text(
                        busy
                            ? 'Please wait…'
                            : register
                                ? 'Create account'
                                : 'Sign in',
                      ),
                    ),
                    if (!demoMode) TextButton(
                      onPressed: busy
                          ? null
                          : () => setState(() => register = !register),
                      child: Text(
                        register
                            ? 'Already have an account? Sign in'
                            : 'Create a student account',
                      ),
                    ),
                    if (!demoMode) TextButton(
                      onPressed: busy
                          ? null
                          : () async {
                              if (!email.text.contains('@')) {
                                setState(
                                    () => error = 'Enter your email first.');
                                return;
                              }
                              try {
                                await ref.read(apiProvider).post(
                                  '/auth/forgot-password',
                                  {'email': email.text.trim()},
                                );
                                if (mounted) {
                                  setState(
                                    () => error =
                                        'Password reset requested. Check your inbox.',
                                  );
                                }
                              } catch (e) {
                                setState(() => error = message(e));
                              }
                            },
                      child: const Text('Forgot password?'),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      );
}
