FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL=/api
ARG VITE_PI_HOSTNAME=pointage.local
ARG VITE_STREAM_PORT=8080
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_PI_HOSTNAME=$VITE_PI_HOSTNAME
ENV VITE_STREAM_PORT=$VITE_STREAM_PORT
RUN npm run build

FROM nginx:alpine AS serve
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]