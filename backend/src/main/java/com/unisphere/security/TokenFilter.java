package com.unisphere.security;

import com.google.firebase.FirebaseApp;
import com.google.firebase.auth.FirebaseAuth;
import com.unisphere.repository.Documents;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
import java.io.IOException;
import java.util.*;

@Component
public class TokenFilter extends OncePerRequestFilter {
    private final FirebaseApp app; private final Documents documents; private final ObjectMapper json;
    public TokenFilter(FirebaseApp app, Documents documents, ObjectMapper json) { this.app=app; this.documents=documents; this.json=json; }
    protected boolean shouldNotFilter(HttpServletRequest r) { return r.getMethod().equals("OPTIONS") || r.getRequestURI().equals("/actuator/health") || Set.of("/api/auth/login","/api/auth/register","/api/auth/reset","/api/auth/forgot-password","/api/auth/refresh").contains(r.getRequestURI()); }
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain) throws ServletException, IOException {
        try {
            String header=req.getHeader("Authorization");
            if(header==null || !header.startsWith("Bearer ")) throw new IllegalArgumentException();
            String uid=FirebaseAuth.getInstance(app).verifyIdToken(header.substring(7)).getUid();
            String role=String.valueOf(documents.get("users",uid).get("role"));
            if(!Set.of("student","faculty","admin","superadmin").contains(role)) throw new IllegalArgumentException();
            var auth=new UsernamePasswordAuthenticationToken(new Identity(uid,role),null,List.of(new SimpleGrantedAuthority("ROLE_"+role)));
            SecurityContextHolder.getContext().setAuthentication(auth);
        } catch(Exception e) {
            res.setStatus(401); res.setContentType("application/json"); json.writeValue(res.getOutputStream(),Map.of("error",Map.of("code","UNAUTHORIZED","message","A valid Firebase identity and profile are required"))); return;
        }
        try { chain.doFilter(req,res); } finally { SecurityContextHolder.clearContext(); }
    }
}
