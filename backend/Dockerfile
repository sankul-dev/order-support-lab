# --- build stage: compile the Java app with Maven ---
FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -B -q dependency:go-offline
COPY src ./src
RUN mvn -B -q package -DskipTests

# --- run stage: small Java runtime image ---
FROM eclipse-temurin:17-jre
WORKDIR /app
COPY --from=build /src/target/order-service-1.0.0.jar app.jar
RUN mkdir -p /app/logs
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
