package com.krishisahayak.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

/**
 * Prediction Entity
 * Stores crop recommendation history for each user.
 * Allows users to see their past predictions on the Dashboard.
 */
@Entity
@Table(name = "predictions")
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class Prediction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    // Link to the user (Many predictions → One user)
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id")
    private User user;

    // Input parameters
    @Column(nullable = false)
    private String district;

    @Column(name = "nitrogen")
    private Double nitrogen;

    @Column(name = "phosphorus")
    private Double phosphorus;

    @Column(name = "potassium")
    private Double potassium;

    @Column(name = "ph_value")
    private Double phValue;

    @Column
    private Double temperature;

    @Column
    private Double humidity;

    @Column
    private Double rainfall;

    // Prediction output (stored as JSON string)
    @Column(name = "top_crop", nullable = false)
    private String topCrop;

    @Column(name = "top_confidence")
    private Double topConfidence;

    @Column(name = "all_predictions", columnDefinition = "TEXT")
    private String allPredictions;  // JSON string of all 3 predictions

    @Column(name = "created_at")
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }
}
