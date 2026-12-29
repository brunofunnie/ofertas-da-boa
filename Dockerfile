FROM node:24-bookworm-slim
WORKDIR /app
COPY *.js package.json ./
COPY public public
RUN mkdir /data && chown node:node /data
ENV PORT=8000 DATA_DIR=/data NODE_ENV=production
USER node
EXPOSE 8000
CMD ["node", "server.js"]
