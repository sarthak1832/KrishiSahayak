package com.krishisahayak.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;

@Data
public class PredictionRequest {
    @DecimalMin("0") @DecimalMax("300")
    private Double N;

    @DecimalMin("0") @DecimalMax("200")
    private Double P;

    @DecimalMin("0") @DecimalMax("300")
    private Double K;

    @DecimalMin("3.0") @DecimalMax("10.0")
    private Double ph;

    @DecimalMin("5.0") @DecimalMax("50.0")
    private Double temperature;

    @DecimalMin("10.0") @DecimalMax("100.0")
    private Double humidity;

    @DecimalMin("50.0") @DecimalMax("5000.0")
    private Double rainfall;

    @NotBlank
    private String district;
}
