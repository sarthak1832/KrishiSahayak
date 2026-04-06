package com.krishisahayak.service;

import com.krishisahayak.dto.AuthResponse;
import com.krishisahayak.dto.LoginRequest;
import com.krishisahayak.dto.RegisterRequest;
import com.krishisahayak.entity.User;
import com.krishisahayak.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

/**
 * AuthService - Handles user registration and login.
 *
 * Password Security:
 * - BCrypt hashing: password is irreversibly hashed before storing
 * - Even we cannot see original password
 * - BCrypt automatically adds salt to prevent rainbow table attacks
 */
@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final AuthenticationManager authenticationManager;

    /**
     * Register a new farmer.
     * Validates email uniqueness, hashes password, saves user.
     */
    public AuthResponse register(RegisterRequest request) {
        if (userRepository.existsByEmail(request.getEmail())) {
            throw new RuntimeException("Email already registered: " + request.getEmail());
        }

        // Create user with hashed password
        User user = User.builder()
                .name(request.getName())
                .email(request.getEmail())
                .password(passwordEncoder.encode(request.getPassword()))
                .phone(request.getPhone())
                .district(request.getDistrict())
                .preferredLanguage(request.getPreferredLanguage() != null
                        ? request.getPreferredLanguage() : "en")
                .build();

        userRepository.save(user);

        String token = jwtService.generateToken(user);

        return AuthResponse.builder()
                .token(token)
                .userId(user.getId())
                .name(user.getName())
                .email(user.getEmail())
                .district(user.getDistrict())
                .preferredLanguage(user.getPreferredLanguage())
                .message("Registration successful!")
                .build();
    }

    /**
     * Login an existing farmer.
     * AuthenticationManager verifies email + password.
     */
    public AuthResponse login(LoginRequest request) {
        // This throws BadCredentialsException if email/password wrong
        authenticationManager.authenticate(
                new UsernamePasswordAuthenticationToken(
                        request.getEmail(),
                        request.getPassword()
                )
        );

        User user = userRepository.findByEmail(request.getEmail())
                .orElseThrow(() -> new RuntimeException("User not found"));

        String token = jwtService.generateToken(user);

        return AuthResponse.builder()
                .token(token)
                .userId(user.getId())
                .name(user.getName())
                .email(user.getEmail())
                .district(user.getDistrict())
                .preferredLanguage(user.getPreferredLanguage())
                .message("Login successful!")
                .build();
    }
}
