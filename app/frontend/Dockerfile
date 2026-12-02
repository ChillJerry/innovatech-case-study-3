FROM nginx:stable-alpine

# Remove default website
RUN rm -rf /usr/share/nginx/html/*

# Copy HR management portal
COPY index.html /usr/share/nginx/html/index.html

# Copy employee self-service portal
COPY employee.html /usr/share/nginx/html/employee.html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]