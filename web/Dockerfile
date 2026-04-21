FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci

COPY . .

# Dev mode — no build needed
CMD ["npm", "run", "dev"]
