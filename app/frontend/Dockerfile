
FROM nginx:stable-alpine

# Remove default website
RUN rm -rf /usr/share/nginx/html/*

# Copy our HR portal
COPY index.html /usr/share/nginx/html/index.html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
