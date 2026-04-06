package com.krishisahayak.repository;

import com.krishisahayak.entity.Prediction;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface PredictionRepository extends JpaRepository<Prediction, Long> {

    // Find all predictions for a user, newest first
    List<Prediction> findByUserIdOrderByCreatedAtDesc(Long userId);

    // Find predictions by district
    List<Prediction> findByDistrict(String district);

    // Count how many times a crop was recommended
    @Query("SELECT p.topCrop, COUNT(p) FROM Prediction p GROUP BY p.topCrop ORDER BY COUNT(p) DESC")
    List<Object[]> findMostRecommendedCrops();
}
