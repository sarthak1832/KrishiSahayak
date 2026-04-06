package com.krishisahayak.controller;

import com.krishisahayak.dto.PredictionRequest;
import com.krishisahayak.entity.Prediction;
import com.krishisahayak.entity.User;
import com.krishisahayak.service.PredictionService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class PredictionController {

    private final PredictionService predictionService;

    /**
     * POST /api/predict
     * Get crop recommendations (works with or without login).
     * If logged in (@AuthenticationPrincipal user ≠ null), saves to history.
     */
    @PostMapping("/predict")
    public ResponseEntity<Map<String, Object>> predict(
            @Valid @RequestBody PredictionRequest request,
            @AuthenticationPrincipal User user  // null if not logged in
    ) {
        try {
            Map<String, Object> result = predictionService.predict(request, user);
            return ResponseEntity.ok(result);
        } catch (Exception e) {
            return ResponseEntity.status(503)
                    .body(Map.of("detail", "ML service unavailable: " + e.getMessage()));
        }
    }

    /**
     * GET /api/predictions/history
     * Get logged-in user's prediction history (requires JWT).
     */
    @GetMapping("/predictions/history")
    public ResponseEntity<List<Prediction>> getHistory(
            @AuthenticationPrincipal User user
    ) {
        List<Prediction> history = predictionService.getUserHistory(user.getId());
        return ResponseEntity.ok(history);
    }
}
