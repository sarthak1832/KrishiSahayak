package com.krishisahayak.repository;

import com.krishisahayak.entity.User;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

/**
 * UserRepository
 *
 * Spring Data JPA automatically generates SQL queries from method names.
 * No need to write SQL - just define method signatures!
 *
 * Example: findByEmail("farmer@gmail.com")
 * → SELECT * FROM users WHERE email = 'farmer@gmail.com'
 */
@Repository
public interface UserRepository extends JpaRepository<User, Long> {
    Optional<User> findByEmail(String email);
    boolean existsByEmail(String email);
}
