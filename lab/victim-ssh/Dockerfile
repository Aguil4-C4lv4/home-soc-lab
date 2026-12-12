# Víctima SSH con contraseñas débiles. SOLO para el lab aislado.
FROM debian:12-slim

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        openssh-server rsyslog sudo procps passwd \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /run/sshd /var/log/soclab

# Usuarios con contraseñas de diccionario (rockyou las contiene)
RUN useradd -m -s /bin/bash admin   && echo 'admin:password123' | chpasswd \
 && useradd -m -s /bin/bash soporte && echo 'soporte:qwerty'    | chpasswd \
 && usermod -aG sudo admin

RUN sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config \
 && sed -i 's/^#\?LogLevel.*/LogLevel VERBOSE/' /etc/ssh/sshd_config \
 && sed -i '/imklog/s/^/#/' /etc/rsyslog.conf \
 && echo 'auth,authpriv.*  /var/log/soclab/auth.log' > /etc/rsyslog.d/50-soclab.conf

EXPOSE 22
CMD ["sh", "-c", "rsyslogd && exec /usr/sbin/sshd -D -e 2>>/var/log/soclab/sshd-stderr.log"]
