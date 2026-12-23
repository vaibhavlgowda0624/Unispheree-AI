package com.unisphere.config;
import com.unisphere.security.TokenFilter;
import org.springframework.context.annotation.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.web.cors.*;
import java.util.*;

@Configuration @EnableMethodSecurity
public class SecurityConfig {
    @Bean SecurityFilterChain chain(HttpSecurity http, TokenFilter filter) throws Exception {
        return http.csrf(c->c.disable()).cors(c->{}).sessionManagement(c->c.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(c->c.requestMatchers("/actuator/health","/api/auth/login","/api/auth/register","/api/auth/reset","/api/auth/forgot-password","/api/auth/refresh").permitAll().anyRequest().authenticated())
            .addFilterBefore(filter, UsernamePasswordAuthenticationFilter.class).exceptionHandling(c->c.accessDeniedHandler((r,s,e)->{s.setStatus(403);s.setContentType("application/json");s.getWriter().write("{\"error\":{\"code\":\"FORBIDDEN\",\"message\":\"Permission denied\"}}");})).build();
    }
    @Bean CorsConfigurationSource cors(@Value("${unisphere.cors-allowed-origins}") String origins) {
        var c=new CorsConfiguration(); c.setAllowedOrigins(Arrays.asList(origins.split(","))); c.setAllowedMethods(List.of("GET","POST","PUT","PATCH","DELETE","OPTIONS")); c.setAllowedHeaders(List.of("Authorization","Content-Type"));
        var source=new UrlBasedCorsConfigurationSource(); source.registerCorsConfiguration("/api/**",c); return source;
    }
}
