import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'core/api.dart';
import 'features/auth/presentation/auth.dart';
import 'features/campus/presentation/home.dart';

void main() => runApp(const ProviderScope(child: UniSphere()));

class UniSphere extends ConsumerStatefulWidget {
  const UniSphere({super.key});
  @override
  ConsumerState<UniSphere> createState() => _UniSphereState();
}

class _UniSphereState extends ConsumerState<UniSphere> {
  final ready = ValueNotifier<bool>(false);
  late final GoRouter router = GoRouter(routes: [
    GoRoute(
        path: '/',
        builder: (context, state) => ValueListenableBuilder<bool>(
              valueListenable: ready,
              builder: (context, isReady, _) => !isReady
                  ? const Scaffold(
                      body: Center(child: CircularProgressIndicator()))
                  : Consumer(
                      builder: (context, ref, _) =>
                          ref.watch(sessionProvider) == null
                              ? const AuthScreen()
                              : const HomeScreen()),
            )),
    GoRoute(
        path: '/events',
        builder: (context, state) =>
            const CollectionScreen(title: 'Events', path: 'events')),
    GoRoute(
        path: '/clubs',
        builder: (context, state) =>
            const CollectionScreen(title: 'Clubs', path: 'clubs')),
    GoRoute(path: '/more', builder: (context, state) => const MoreScreen()),
    GoRoute(
        path: '/profile', builder: (context, state) => const ProfileScreen()),
  ]);
  @override
  void initState() {
    super.initState();
    Future.microtask(() async {
      final user = await ref.read(apiProvider).restore();
      ref.read(sessionProvider.notifier).state = user;
      if (mounted) ready.value = true;
    });
  }

  @override
  void dispose() {
    router.dispose();
    ready.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp.router(
        debugShowCheckedModeBanner: false,
        title: 'UniSphere AI',
        theme: ThemeData(
          useMaterial3: true,
          brightness: Brightness.dark,
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xff9d82ff),
            brightness: Brightness.dark,
          ).copyWith(
            primary: const Color(0xffb9a7ff),
            surface: const Color(0xff171626),
            surfaceContainerLow: const Color(0xff211f33),
            surfaceContainerHighest: const Color(0xff302c48),
          ),
          scaffoldBackgroundColor: const Color(0xff100f1d),
          appBarTheme: const AppBarTheme(
            backgroundColor: Color(0xff100f1d),
            centerTitle: false,
            scrolledUnderElevation: 0,
          ),
          cardTheme: CardThemeData(
            color: const Color(0xff211f33),
            elevation: 0,
            shape:
                RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
          ),
          filledButtonTheme: FilledButtonThemeData(
            style: FilledButton.styleFrom(
              minimumSize: const Size(0, 48),
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14)),
            ),
          ),
          navigationBarTheme: const NavigationBarThemeData(
            backgroundColor: Color(0xff171626),
            height: 70,
          ),
          inputDecorationTheme: const InputDecorationTheme(
            border: OutlineInputBorder(
                borderRadius: BorderRadius.all(Radius.circular(14))),
            contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 16),
            filled: true,
            fillColor: Color(0xff211f33),
          ),
        ),
        routerConfig: router,
      );
}
