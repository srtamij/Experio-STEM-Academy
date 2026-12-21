FROM node:24-bookworm-slim
WORKDIR /app
COPY package.json ./
COPY docs ./docs
COPY backend ./backend
RUN mkdir /data && chown node:node /data
USER node
ENV HOST=0.0.0.0 PORT=8080 NODE_ENV=production DB_PATH=/data/academy.sqlite
EXPOSE 8080
VOLUME ["/data"]
CMD ["node","backend/server.mjs"]
