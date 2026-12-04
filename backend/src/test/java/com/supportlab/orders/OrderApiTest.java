package com.supportlab.orders;

import com.supportlab.orders.fault.FaultSwitch;
import com.supportlab.orders.fault.FaultSwitch.Fault;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.notNullValue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class OrderApiTest {

    @Autowired MockMvc mvc;
    @Autowired FaultSwitch faults;
    String token;

    @BeforeEach
    void login() throws Exception {
        String json = mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"support\",\"password\":\"support123\"}"))
                .andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        token = json.replaceAll(".*\"token\":\"([^\"]+)\".*", "$1");
    }

    @AfterEach
    void resetFaults() {
        for (Fault f : Fault.values()) faults.set(f, false);
    }

    @Test
    void ordersNeedLogin() throws Exception {
        mvc.perform(get("/api/orders"))
                .andExpect(status().isUnauthorized())
                .andExpect(header().exists("X-Request-Id"));
    }

    @Test
    void createAndPayOrder() throws Exception {
        String created = mvc.perform(post("/api/orders").header("Authorization", "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"customerName\":\"Asha\",\"product\":\"Sensor\",\"quantity\":2,\"amount\":499.00}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.status").value("PENDING"))
                .andReturn().getResponse().getContentAsString();
        String id = created.replaceAll(".*\"id\":(\\d+).*", "$1");

        mvc.perform(post("/api/orders/" + id + "/pay").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("PAID"));
    }

    @Test
    void validationErrorReturns400WithRequestId() throws Exception {
        mvc.perform(post("/api/orders").header("Authorization", "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON).content("{\"product\":\"x\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error").value("VALIDATION_FAILED"))
                .andExpect(jsonPath("$.requestId", notNullValue()));
    }

    @Test
    void paymentGatewayFaultReturns502() throws Exception {
        String created = mvc.perform(post("/api/orders").header("Authorization", "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"customerName\":\"Ravi\",\"product\":\"Valve\",\"quantity\":1,\"amount\":120}"))
                .andReturn().getResponse().getContentAsString();
        String id = created.replaceAll(".*\"id\":(\\d+).*", "$1");
        faults.set(Fault.PAYMENT_GATEWAY, true);

        mvc.perform(post("/api/orders/" + id + "/pay").header("Authorization", "Bearer " + token))
                .andExpect(status().isBadGateway())
                .andExpect(jsonPath("$.error").value("PAYMENT_GATEWAY_ERROR"));
    }

    @Test
    void dbFaultReturns500WithoutStackTrace() throws Exception {
        faults.set(Fault.DB_ERROR, true);
        mvc.perform(get("/api/orders/1").header("Authorization", "Bearer " + token))
                .andExpect(status().isInternalServerError())
                .andExpect(jsonPath("$.error").value("INTERNAL_ERROR"));
    }

    @Test
    void healthIsUp() throws Exception {
        mvc.perform(get("/actuator/health")).andExpect(status().isOk());
    }
}
