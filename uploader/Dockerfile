FROM alpine:3.20

RUN apk add --no-cache rsync openssh-client

COPY uploader.sh /usr/local/bin/uploader.sh
RUN chmod +x /usr/local/bin/uploader.sh

CMD ["/usr/local/bin/uploader.sh"]
