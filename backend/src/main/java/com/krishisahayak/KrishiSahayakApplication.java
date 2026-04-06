package com.krishisahayak;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * KrishiSahayak - Main Spring Boot Application Entry Point
 *
 * @SpringBootApplication combines:
 * - @Configuration: Makes this a config class
 * - @EnableAutoConfiguration: Enables Spring Boot auto-config
 * - @ComponentScan: Scans this package for Spring components
 */
@SpringBootApplication
public class KrishiSahayakApplication {
    public static void main(String[] args) {
        SpringApplication.run(KrishiSahayakApplication.class, args);
        System.out.println("✅ KrishiSahayak Backend running on http://localhost:8080");
    }
}
