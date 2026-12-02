ALTER TABLE confessions ADD COLUMN message INTEGER;
CREATE TABLE confession_limits(g INTEGER,u INTEGER,expires INTEGER,PRIMARY KEY(g,u));
CREATE INDEX confession_expiry ON confession_limits(expires);
CREATE TABLE reports(g INTEGER,message INTEGER,review INTEGER,PRIMARY KEY(g,message));
